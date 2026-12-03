
#include "Main.h"
#include <Editor/logo/resource.h>
#include <Window/WindowAppointment.hpp>
#include <Subsystem/Subsystem.h>
#include <Win32Application.h>

int WINAPI WinMain(HINSTANCE hInstance, HINSTANCE, LPSTR, int nCmdShow) {
    const wchar_t* CLASS = ENGINE_LAUNCHER_CLASS; // 使用约定名称
    CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED); // 初始化 COM

    WNDCLASSW wc = {};
    wc.lpfnWndProc = MagicLauncher::WndProc;
    wc.hInstance = hInstance;
    wc.lpszClassName = CLASS;
    wc.hbrBackground = CreateSolidBrush(RGB(25, 25, 25));
    RegisterClassW(&wc);

    int screenW = GetSystemMetrics(SM_CXSCREEN);
    int screenH = GetSystemMetrics(SM_CYSCREEN);
    int x = (screenW - winW) / 2;
    int y = (screenH - winH) / 2;

    NotifContext Notif{ encodeToSizeT("SetDpi"),nullptr };
    Core::SubsystemControl::NotificationSubsystem("IMGUI", Notif); // Set Imgui Dpi Scale
    MagicLauncher::WindowsContext::Get().hWnd = CreateWindowW(CLASS, L"Engine Launcher",
        WS_POPUP,
        x, y, winW, winH,
        nullptr, nullptr, hInstance, nullptr);

    HWND hwnd = MagicLauncher::WindowsContext::Get().hWnd;
    HICON hIcon = LoadIcon(GetModuleHandle(NULL), MAKEINTRESOURCE(IDI_ENGINE_ICON));
    if (hIcon)
    {
        SendMessage(hwnd, WM_SETICON, ICON_BIG, (LPARAM)hIcon);   // 大图标（任务栏）
        SendMessage(hwnd, WM_SETICON, ICON_SMALL, (LPARAM)hIcon);   // 小图标（标题栏）
    }
    
    SubSystemError error = Core::SubsystemControl::Init();// 初始化子系统
    if (!error.error) {
        //每个进程有独立的虚拟地址空间，泄漏只影响自己的进程，不会污染其他程序或系统 所以不需要释放了
        std::stringstream ss;
        ss << "There was a problem during engine initialization!\n";
        ss << "Problem Subsystem: " << error.target << "\n";
#ifdef _DEBUG
        __debugbreak();
#endif // _DEBUG

        OutputDebugStringA(ss.str().c_str());
        return 0;
    }

    MagicLauncher::Win32Application::Get().InitializeUI(); // UI初始化
    ShowWindow(hwnd, SW_SHOW);


    MSG msg;
    while (true) {
        // 有消息处理消息，没消息执行 Tick
        while (PeekMessage(&msg, nullptr, 0, 0, PM_REMOVE)) {
            if (msg.message == WM_QUIT) {
                goto exit_loop;  // 或 return
            }
            TranslateMessage(&msg);
            DispatchMessage(&msg);
        }

        MagicLauncher::Tick();
    }
    exit_loop:

    MagicLauncher::Win32Application::Get().EndUI(); // 结束UI
	Core::SubsystemControl::Uninstall(); // 卸载子系统

    // Clear out the WindowsClass we registered
    ::UnregisterClassW (ENGINE_EDITOR_CLASS, ::GetModuleHandle (nullptr));
    CoUninitialize();
    return 0;
}

namespace MagicLauncher {
    void Tick()
    {
		Win32Application::Get().Tick();
    }
}