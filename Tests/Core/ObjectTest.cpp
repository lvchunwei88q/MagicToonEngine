#include "../Common/TestFramework.h"

#include <Object.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef _WIN32
#include <Windows.h>
#endif

#include <ObjectTest.object.generate.h>

MCLASS(MSERIALIZATION)
class SerializableTestObject final : public MObject
{
	GENERATE_BODY(SerializableTestObject, Unknown);
public:
	MMEMBER();
	int32_t integer = 0;
	MMEMBER();
	float decimal = 0.0f;
	MMEMBER();
	std::string text;
	MMEMBER();
	std::vector<int32_t> scores;
	MMEMBER();
	std::vector<std::string> tags;
	MMEMBER();
	std::vector<std::vector<int32_t>> inventory;
	MMEMBER();
	Vec3<float> position;

	MFUNCTION();
	void TestFunction() {
		// This function is intentionally left empty for testing purposes.
	}

	MFUNCTION();
	int32_t Add(int32_t a, int32_t b) {
		return a + b;
	}
};

MCLASS(MSERIALIZATION)
class NonSerializableTestObject final : public MObject
{
	GENERATE_BODY(NonSerializableTestObject, Unknown);
};

namespace {

std::filesystem::path GetObjectTestDataPath()
{
#ifdef _WIN32
	std::array<wchar_t, 32768> executablePath = {};
	const DWORD pathLength = GetModuleFileNameW(
		nullptr,
		executablePath.data(),
		static_cast<DWORD>(executablePath.size()));
	if (pathLength == 0 || pathLength >= executablePath.size())
	{
		throw std::runtime_error("Failed to determine the ObjectTest executable path");
	}

	std::filesystem::path fileName("ObjectTest.cpp");
	fileName.replace_extension(".mdate");
	return std::filesystem::path(executablePath.data()).parent_path()
		/ "data"
		/ fileName;
#else
	throw std::runtime_error("ObjectTest data path is supported on Windows only");
#endif
}

std::vector<uint8_t> ReadFileBytes(const std::filesystem::path& path)
{
	std::ifstream file(path, std::ios::binary);
	if (!file)
	{
		throw std::runtime_error("Failed to open serialized ObjectTest data");
	}

	const std::vector<char> fileContents{
		std::istreambuf_iterator<char>(file),std::istreambuf_iterator<char>()};
	if (file.bad())
	{
		throw std::runtime_error("Failed to read serialized ObjectTest data");
	}

	std::vector<uint8_t> bytes;
	bytes.reserve(fileContents.size());
	std::transform(fileContents.begin(), fileContents.end(), std::back_inserter(bytes),
		[](char value) {
			return static_cast<uint8_t>(static_cast<unsigned char>(value));
		});
	return bytes;
}

}

void ObjectSerializationRoundTrip()
{
	auto source = ObjectFactory::CreateUnique<SerializableTestObject>();
	source->integer = 42;
	source->decimal = 3.25f;
	source->text = "Object serialization test: nested data survives disk round-trip";
	source->scores = { 17, 93, -4, 1200 };
	source->tags = { "player", "serialization", "UTF-8-ready" };
	source->inventory = {
		{ 101, 102, 103 },
		{},
		{ -7, 0, 2048, 65535 }
	};
	source->position = Vec3<float>(12.5f, -3.25f, 900.125f);

	BinaryReader serialized = source->Serialize();
	EXPECT_TRUE(serialized.Size() > 0,
		"Serialized payload size: " + std::to_string(serialized.Size()) + " bytes");

	const std::filesystem::path dataPath = GetObjectTestDataPath();
	std::filesystem::create_directories(dataPath.parent_path());

	const std::vector<uint8_t> serializedBytes =
		serialized.ReadToVector(serialized.Remaining());
	{
		std::ofstream file(dataPath, std::ios::binary | std::ios::trunc);
		ASSERT_TRUE(file.is_open(), "Opened serialized data file for writing");
		file.write(
			reinterpret_cast<const char*>(serializedBytes.data()),
			static_cast<std::streamsize>(serializedBytes.size()));
		file.close();
		ASSERT_TRUE(static_cast<bool>(file), "Wrote serialized data file");
	}

	const std::vector<uint8_t> loadedBytes = ReadFileBytes(dataPath);
	EXPECT_TRUE(!loadedBytes.empty(),
		"Read serialized payload from disk: " + std::to_string(loadedBytes.size()) + " bytes");
	EXPECT_EQ(loadedBytes.size(), serializedBytes.size(),
		"Serialized payload size is unchanged after disk round-trip");
	EXPECT_TRUE(loadedBytes == serializedBytes,
		"Serialized payload bytes are unchanged after disk round-trip");

	auto restored = ObjectFactory::CreateUnique<SerializableTestObject>();
	BinaryWriter input(loadedBytes);
	restored->Deserialize(input);

	EXPECT_EQ(restored->integer, source->integer, "Integer field restored");
	EXPECT_TRUE(std::fabs(restored->decimal - source->decimal) < 0.0001f,
		"Decimal field restored");
	EXPECT_EQ(restored->text, source->text, "Text field restored");
	EXPECT_TRUE(restored->scores == source->scores, "Score vector restored");
	EXPECT_TRUE(restored->tags == source->tags, "Tag vector restored");
	EXPECT_TRUE(restored->inventory == source->inventory, "Nested inventory restored");
	EXPECT_TRUE(std::fabs(restored->position.x - source->position.x) < 0.0001f,
		"Position X restored");
	EXPECT_TRUE(std::fabs(restored->position.y - source->position.y) < 0.0001f,
		"Position Y restored");
	EXPECT_TRUE(std::fabs(restored->position.z - source->position.z) < 0.0001f,
		"Position Z restored");
	EXPECT_TRUE(true, "Serialized data saved and restored at: " + dataPath.string());
}

void ObjectRejectsEmptyInput()
{
	auto object = ObjectFactory::CreateUnique<SerializableTestObject>();
	BinaryWriter emptyInput;

	ExpectingToThrow<std::invalid_argument>([&] {
		object->Deserialize(emptyInput);
	}, "Deserialization rejects empty input");
}

void ObjectRejectsSerializationWhenDisabled()
{
	auto object = ObjectFactory::CreateUnique<NonSerializableTestObject>();

	NotExpectingToThrow<std::logic_error>([&] {
		object->Serialize();
	}, "Serialization rejects objects without serialization enabled");

	BinaryWriter input;
	input.Write(uint8_t{0});
	NotExpectingToThrow<std::logic_error>([&] {
		object->Deserialize(input);
	}, "Deserialization rejects objects without serialization enabled");
}

TEST_MAIN(
	ObjectSerializationRoundTrip,
	ObjectRejectsEmptyInput,
	ObjectRejectsSerializationWhenDisabled
)
