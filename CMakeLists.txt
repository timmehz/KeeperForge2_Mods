# All our mods at once: open this folder in Visual Studio, choose "x86 Release" and Build All. Each mod can also be opened and
# built on its own. What is to be installed comes out in out/build/x86-release/mods, one folder a mod.
cmake_minimum_required(VERSION 3.25)
project(KeeperForge2Mods LANGUAGES CXX)

# folder: the mod's folder here. target: its add_library name. installed: its folder in the game's KeeperForge2\mods.
function(add_mod folder target installed)
	add_subdirectory("${folder}")
	# One folder for every configuration; the mod's data folder follows its DLL.
	set_target_properties(${target} PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/mods/${installed}")
endfunction()

# A mod with no code: only its content.yml and data folder are put together.
function(add_content_mod folder installed)
	set(MOD_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/mods/${installed}")
	add_subdirectory("${folder}")
endfunction()

# A new mod gets a line here.
add_mod(ArcaneVaultMod ArcaneVaultMod "Arcane Vault")
add_mod(ChristmasMod ChristmasMod "Christmas")
add_content_mod(VoidOrbMod "Void Orb")
