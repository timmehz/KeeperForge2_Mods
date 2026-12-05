# The Christmas mod, a project of its own. Open this folder in Visual Studio (CMake) or run CMake on it with a 32-bit (x86) MSVC toolchain, the same compiler KeeperForge2 is
# built with.
cmake_minimum_required(VERSION 3.25)
project(ChristmasMod LANGUAGES CXX)

if(NOT CMAKE_SIZEOF_VOID_P EQUAL 4)
	message(FATAL_ERROR "Build the mod 32-bit (x86): Dungeon Keeper 2 and KeeperForge2 are 32-bit. In Visual Studio choose the "
		"\"x86 Release\" or \"x86 Debug\" configuration (this folder's CMakePresets.json); elsewhere use a 32-bit MSVC toolchain.")
endif()

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# The mod SDK headers (IMod.h, ModApi.h, ModContent.h), from KeeperForge2's source. By default the KeeperForge2 folder beside
# the KeeperForge2_Mods folder this mod is in; if yours is elsewhere, set KEEPERFORGE2_SDK to its Runtime/Include.
set(KEEPERFORGE2_SDK "${CMAKE_CURRENT_SOURCE_DIR}/../../KeeperForge2/Runtime/Include" CACHE PATH "Folder holding IMod.h, ModApi.h and ModContent.h")
if(NOT EXISTS "${KEEPERFORGE2_SDK}/ModApi.h")
	message(FATAL_ERROR "KeeperForge2's mod headers are not in \"${KEEPERFORGE2_SDK}\". Put KeeperForge2's source in a folder named "
		"KeeperForge2 beside KeeperForge2_Mods, or set KEEPERFORGE2_SDK to its Runtime/Include folder.")
endif()

add_library(ChristmasMod SHARED Christmas.cpp ChristmasLights.cpp Firepit.cpp Ice.cpp Santa.cpp SantaHats.cpp SnowDrifts.cpp Snowmen.cpp)
target_include_directories(ChristmasMod PRIVATE "${KEEPERFORGE2_SDK}")
set_target_properties(ChristmasMod PROPERTIES OUTPUT_NAME "Christmas")

# The mod's art next to the DLL, so what is to be installed is in one place. Copied at every build, also when only the art changed.
add_custom_target(ChristmasData ALL
	COMMAND ${CMAKE_COMMAND} -E copy_directory "${CMAKE_CURRENT_SOURCE_DIR}/data" "$<TARGET_FILE_DIR:ChristmasMod>/data"
	COMMENT "Copying the mod's data folder next to Christmas.dll")
add_dependencies(ChristmasData ChristmasMod)
