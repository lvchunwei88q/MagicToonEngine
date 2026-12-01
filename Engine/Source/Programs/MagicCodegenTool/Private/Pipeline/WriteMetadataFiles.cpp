#include "Pipeline/GeneralPipeline.h"
#include <algorithm>
#include <exception>
#include <fstream>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>

// Core Libraries
#include <IO.h>							// IO
#include <Jobsystem/Jobsystem.h>		// Jobsystem

namespace MCT {
	namespace GeneralPipeline {
		bool GenerateMetadataFile() {
			const auto& generatedMetadata = MagicGeneralPipelinedData::Get().GetRefGeneratedHeaders();
			std::mutex errorsMutex;
			std::vector<std::string> errors;

			Core::JobSystem::Get().ParallelFor(static_cast<uint32_t>(generatedMetadata.size()),
				[&generatedMetadata, &errorsMutex, &errors](uint32_t index) {
					const auto& metadata = generatedMetadata[index];
					try
					{
						// Extract the file name from the path and remove the extension
						const IO::path headerStem = metadata.headerPath.stem();
						const IO::path outputDirectory =
							MagicGeneralPipelinedData::Get().GetRefGeneratePath()
							/ "Object" / std::filesystem::u8path(metadata.moduleName);
						if (!IO::CreateDirectory(outputDirectory))
						{
							throw std::runtime_error(
								"Could not create generated header directory");
						}

						IO::path outputFileName = headerStem;
						outputFileName += u8".object.generate.h";
						const IO::path outputPath = outputDirectory / outputFileName;
						std::ofstream output(
							outputPath,
							std::ios::binary | std::ios::trunc);
						if (!output)
						{
							throw std::runtime_error("Could not open generated header for writing");
						}
						output.write(
							metadata.contents.data(),
							static_cast<std::streamsize>(metadata.contents.size()));
						output.close();
						if (!output)
						{
							throw std::runtime_error("Could not write generated header");
						}
					}
					catch (const std::exception& error)
					{
						std::lock_guard<std::mutex> lock(errorsMutex);
						errors.push_back(
							"Could not write generated metadata for " +
							metadata.headerPath.string() + ": " + error.what());
					}
				});

			std::sort(errors.begin(), errors.end());
			for (const std::string& error : errors)
			{
				Utilitie::Log::Error(error);
			}
			if (!errors.empty())
			{
				Utilitie::Log::Error(
					"Generated header writing failed for " +
					std::to_string(errors.size()) + " file(s)");
				return false;
			}
			return true;
		}
	}
}
