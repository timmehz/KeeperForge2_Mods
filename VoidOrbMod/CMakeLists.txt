# The Void Orb mod has no code, so nothing is compiled: building it only puts content.yml and the data folder together, ready to be
# installed (out/build/<configuration>/mods/Void Orb, or this folder's own out when it is opened alone). Copying the two by hand
# does the same.
cmake_minimum_required(VERSION 3.25)
project(VoidOrbMod LANGUAGES NONE)

# KeeperForge2_Mods' CMakeLists.txt says where; alone it is the build folder.
if(NOT DEFINED MOD_OUTPUT_DIRECTORY)
	set(MOD_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}")
endif()

# At every build, also when only the art changed.
add_custom_target(VoidOrbMod ALL
	COMMAND ${CMAKE_COMMAND} -E make_directory "${MOD_OUTPUT_DIRECTORY}"
	COMMAND ${CMAKE_COMMAND} -E copy_if_different "${CMAKE_CURRENT_SOURCE_DIR}/content.yml" "${MOD_OUTPUT_DIRECTORY}/content.yml"
	COMMAND ${CMAKE_COMMAND} -E copy_directory "${CMAKE_CURRENT_SOURCE_DIR}/data" "${MOD_OUTPUT_DIRECTORY}/data"
	COMMENT "Putting the Void Orb mod together")
