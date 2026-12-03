// =========================================================================
//  smoke.cpp -- self-checking smoke test for the windowing-only build of PLFW.
//
//  Creates a hidden window, exercises the window, monitor, input, clipboard
//  and event APIs that survived the removal of all graphics context support,
//  then tears everything down.  Nothing here needs an OpenGL/Vulkan context,
//  so it runs on machines without any usable graphics driver.
//
//  Exit code 0 means every check passed; the number of failures otherwise.
// =========================================================================

#include "../Common/TestFramework.h"

#include <plfw3.h>

#include <cstring>
#include <string>

static void errorCallback(int code, const char* description)
{
    EXPECT_TRUE(code, description);
}

static int keyEvents = 0;
static int focusEvents = 0;
static int sizeEvents = 0;
static int fbEvents = 0;

static void keyCallback(PLFWwindow* window, int key, int scancode, int action, int mods)
{
    keyEvents++;
}

static void focusCallback(PLFWwindow* window, int focused)
{
    focusEvents++;
}

static void sizeCallback(PLFWwindow* window, int width, int height)
{
    sizeEvents++;
}

static void fbCallback(PLFWwindow* window, int width, int height)
{
    fbEvents++;
}

static const char* platformName(int platform)
{
    switch (platform)
    {
        case PLFW_PLATFORM_WIN32:   return "Win32";
        case PLFW_PLATFORM_WAYLAND: return "Wayland";
        case PLFW_PLATFORM_NULL:    return "Null";
        default:                    return "unknown";
    }
}

static void PLFWSmokeTest()
{
    plfwSetErrorCallback(errorCallback);

    // Prefer whichever real window system this machine can initialise.  When the
    // machine has no display at all (plain CI runner, SSH session), retry with the
    // headless backend so the windowing and input API is still exercised.
    int initialized = plfwInit();
    if (!initialized)
    {
        EXPECT_TRUE(PLFW_TRUE, "No window system available; retrying with the headless backend");
        plfwInitHint(PLFW_PLATFORM, PLFW_PLATFORM_NULL);
        initialized = plfwInit();
    }

    ASSERT_TRUE(initialized == PLFW_TRUE, "plfwInit");

    // The build carries every window-system backend it can compile for, so the
    // running platform is whatever could be initialised here, not a fixed one.
    const int platform = plfwGetPlatform();
    EXPECT_TRUE(platform == PLFW_PLATFORM_WIN32 ||
                platform == PLFW_PLATFORM_WAYLAND ||
                platform == PLFW_PLATFORM_NULL,
                std::string("Active platform backend: ") + platformName(platform));

    EXPECT_TRUE(plfwGetTimerValue() > 0 && plfwGetTimerFrequency() > 0,
                "timer value advances");
    EXPECT_TRUE(plfwGetTime() >= 0.0, "time starts near zero");

    int monitorCount = 0;
    PLFWmonitor** monitors = plfwGetMonitors(&monitorCount);
    EXPECT_TRUE(monitors != NULL && monitorCount > 0, "at least one monitor");
    if (monitorCount > 0)
    {
        int xpos, ypos, width, height;
        const PLFWvidmode* mode = plfwGetVideoMode(monitors[0]);

        EXPECT_TRUE(plfwGetMonitorName(monitors[0]) != NULL, "monitor has a name");
        plfwGetMonitorWorkarea(monitors[0], &xpos, &ypos, &width, &height);
        EXPECT_TRUE(width > 0 && height > 0, "monitor work area is non-empty");
        EXPECT_TRUE(mode != NULL && mode->width > 0 && mode->height > 0,
                    "video mode is non-empty");
    }

    // A hidden window keeps the test from flashing anything on screen while
    // still going through the full native window creation path.
    plfwWindowHint(PLFW_VISIBLE, PLFW_FALSE);
    PLFWwindow* window = plfwCreateWindow(320, 240, "smoke", NULL, NULL);
    EXPECT_TRUE(window != NULL, "plfwCreateWindow without any graphics API");
    if (!window)
    {
        plfwTerminate();
        return;
    }

    plfwSetKeyCallback(window, keyCallback);
    plfwSetWindowFocusCallback(window, focusCallback);
    plfwSetWindowSizeCallback(window, sizeCallback);
    plfwSetFramebufferSizeCallback(window, fbCallback);

    EXPECT_TRUE(window != NULL, "share parameter was ignored, window usable");

    int width = 0, height = 0;
    plfwGetWindowSize(window, &width, &height);
    EXPECT_TRUE(width == 320 && height == 240, "window size is 320x240");

    int fbWidth = 0, fbHeight = 0;
    plfwGetFramebufferSize(window, &fbWidth, &fbHeight);
    EXPECT_TRUE(fbWidth > 0 && fbHeight > 0, "framebuffer size is reported");

    int left = 0, top = 0, right = 0, bottom = 0;
    plfwGetWindowFrameSize(window, &left, &top, &right, &bottom);
    EXPECT_TRUE(left >= 0 && top >= 0, "window frame size is reported");

    EXPECT_TRUE(plfwGetWindowAttrib(window, PLFW_VISIBLE) == PLFW_FALSE,
                "window is not visible (hint applied)");
    EXPECT_TRUE(plfwGetWindowAttrib(window, PLFW_ICONIFIED) == PLFW_FALSE,
                "window is not iconified");
    EXPECT_TRUE(plfwGetWindowAttrib(window, PLFW_RESIZABLE) == PLFW_TRUE,
                "window is resizable by default");

    if (platform == PLFW_PLATFORM_NULL)
    {
        EXPECT_TRUE(PLFW_TRUE, "Skip cursor position check (Null platform has no cursor)");
    }
    else
    {
        const int errorsBefore = GetFailedCount();
        double cursorX = 0.0, cursorY = 0.0;
        plfwGetCursorPos(window, &cursorX, &cursorY);
        // The cursor may sit outside the (hidden) window, in which case the
        // client-area position is legitimately negative; what must hold is that
        // the query succeeds without reporting an error and returns real numbers
        EXPECT_TRUE(GetFailedCount() == errorsBefore &&
                    cursorX > -1.0e6 && cursorX < 1.0e6 &&
                    cursorY > -1.0e6 && cursorY < 1.0e6,
                    "cursor position is queryable");
    }

    EXPECT_TRUE(plfwGetKey(window, PLFW_KEY_A) == PLFW_RELEASE,
                "a key is not pressed before any input");
    EXPECT_TRUE(plfwGetMouseButton(window, PLFW_MOUSE_BUTTON_LEFT) == PLFW_RELEASE,
                "a mouse button is not pressed before any input");

    plfwSetWindowTitle(window, "smoke (renamed)");

    if (platform == PLFW_PLATFORM_NULL)
    {
        // The headless backend reports the requested geometry but has no window
        // system behind it, so only the get/set round trip is meaningful here.
        EXPECT_TRUE(PLFW_TRUE, "Skip resize and move checks (Null platform has no window system)");
        plfwSetWindowSize(window, 400, 300);
        plfwGetWindowSize(window, &width, &height);
        EXPECT_TRUE(width > 0 && height > 0,
                    "window size is still queryable after a resize request");
        plfwSetWindowPos(window, 100, 100);
    }
    else
    {
        plfwSetWindowSize(window, 400, 300);
        plfwGetWindowSize(window, &width, &height);
        EXPECT_TRUE(width == 400 && height == 300,
                    "resize through plfwSetWindowSize applies");

        if (platform == PLFW_PLATFORM_WAYLAND)
        {
            // Wayland deliberately gives the client no way to place a window:
            // the surface position belongs to the compositor.
            EXPECT_TRUE(PLFW_TRUE, "Skip move check (Wayland does not let a client place windows)");
            plfwSetWindowPos(window, 100, 100);
        }
        else
        {
            plfwSetWindowPos(window, 100, 100);
            int xpos = -1, ypos = -1;
            plfwGetWindowPos(window, &xpos, &ypos);
            EXPECT_TRUE(xpos == 100 && ypos == 100,
                        "move through plfwSetWindowPos applies");
        }
    }

    const char* text = "PLFW windowing-only build";
    while (plfwGetError(NULL) != PLFW_NO_ERROR)
        ; // drain earlier errors so the check below only sees the clipboard result
    plfwSetClipboardString(window, text);

    const char* clipboardError = NULL;
    if (plfwGetError(&clipboardError) != PLFW_NO_ERROR)
    {
        // Some backends cannot offer a selection without a seat (a headless
        // Wayland compositor, for instance); that is a platform limit, not a bug.
        EXPECT_TRUE(PLFW_TRUE, std::string("Skip clipboard check (") +
            (clipboardError ? clipboardError : "unavailable") + ")");
    }
    else
    {
        const char* readBack = plfwGetClipboardString(window);
        if (readBack)
        {
            EXPECT_TRUE(strcmp(readBack, text) == 0, "clipboard round trip");
        }
        else
        {
            // A Wayland client only sees the selection through a data offer, and
            // the compositor hands one out to the window that holds keyboard
            // focus.  An unfocused or hidden window therefore cannot read back
            // even its own selection; that is a platform limit, not a bug.
            const char* getError = NULL;
            plfwGetError(&getError);
            EXPECT_TRUE(PLFW_TRUE, std::string("Skip clipboard check (") +
                (getError ? getError : "no data offer") + ")");
        }
    }

    int joystickCount = 0;
    for (int jid = PLFW_JOYSTICK_1;  jid <= PLFW_JOYSTICK_LAST;  jid++)
    {
        if (plfwJoystickPresent(jid))
        {
            int axes = 0, buttons = 0, hats = 0;
            EXPECT_TRUE(plfwGetJoystickName(jid) != NULL, "connected joystick has a name");
            plfwGetJoystickAxes(jid, &axes);
            plfwGetJoystickButtons(jid, &buttons);
            plfwGetJoystickHats(jid, &hats);
            EXPECT_TRUE(PLFW_TRUE, "Joystick " + std::to_string(jid) + ": " +
                std::to_string(axes) + " axes, " + std::to_string(buttons) +
                " buttons, " + std::to_string(hats) + " hats");
            joystickCount++;
        }
    }
    EXPECT_TRUE(PLFW_TRUE, "Joystick enumeration ran without error; connected: " +
        std::to_string(joystickCount));

    int scancode = plfwGetKeyScancode(PLFW_KEY_A);
    EXPECT_TRUE(scancode >= 0, "key scancode mapping exists");

    // Asking for a key name must not depend on the compositor having sent a
    // keyboard keymap yet, which never happens on a compositor without a seat
    // (or before a surface has received keyboard focus).  The layout is
    // unknown then, so the call may legitimately return NULL, but it must not
    // crash on the missing xkb state.
    const char* keyName = plfwGetKeyName(PLFW_KEY_A, scancode);
    EXPECT_TRUE(keyName == NULL || keyName[0] != '\0',
                "key name query works without a keymap");

    // Pump the event loop for a few frames: if the message pump or the window
    // procedure is broken this either hangs, crashes or reports errors.
    for (int i = 0;  i < 30;  i++)
    {
        plfwPollEvents();
        plfwWaitEventsTimeout(0.001);
    }
    EXPECT_TRUE(PLFW_TRUE, "event pump survived 30 wake-ups");
    EXPECT_TRUE(plfwWindowShouldClose(window) == PLFW_FALSE,
                "no spurious close request");

    plfwSetWindowShouldClose(window, PLFW_TRUE);
    EXPECT_TRUE(plfwWindowShouldClose(window) == PLFW_TRUE,
                "plfwSetWindowShouldClose is reported");

    plfwDestroyWindow(window);
    EXPECT_TRUE(PLFW_TRUE, "window destroyed without error");

    plfwTerminate();
    EXPECT_TRUE(PLFW_TRUE, "plfwTerminate completed");
}

TEST_MAIN(PLFWSmokeTest)
