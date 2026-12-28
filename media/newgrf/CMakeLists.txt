# Fest eingebaute NewGRFs: Der Build kopiert sie nach newgrf/ neben das Spiel, dort sucht es selbst danach.
file(GLOB NEWGRF_SOURCE_FILES CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/*.tar)

foreach(NEWGRF_SOURCE_FILE IN LISTS NEWGRF_SOURCE_FILES)
    get_filename_component(NEWGRF_SOURCE_FILE_NAME "${NEWGRF_SOURCE_FILE}" NAME)
    set(NEWGRF_BINARY_FILE "${CMAKE_BINARY_DIR}/newgrf/${NEWGRF_SOURCE_FILE_NAME}")

    add_custom_command(OUTPUT ${NEWGRF_BINARY_FILE}
            COMMAND ${CMAKE_COMMAND} -E copy
                    ${NEWGRF_SOURCE_FILE}
                    ${NEWGRF_BINARY_FILE}
            MAIN_DEPENDENCY ${NEWGRF_SOURCE_FILE}
            COMMENT "Copying ${NEWGRF_SOURCE_FILE_NAME}"
    )

    list(APPEND NEWGRF_BINARY_FILES ${NEWGRF_BINARY_FILE})
endforeach()

add_custom_target(newgrf_files
        ALL
        DEPENDS ${NEWGRF_BINARY_FILES}
)
