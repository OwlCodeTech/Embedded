function(hw_add_cortex_m_firmware target_name)
    if(NOT CORTEX_M_CPU)
        message(FATAL_ERROR "CORTEX_M_CPU is required")
    endif()
    if(NOT HW_STARTUP_FILE)
        message(FATAL_ERROR "HW_STARTUP_FILE is required")
    endif()
    if(NOT HW_LINKER_SCRIPT)
        message(FATAL_ERROR "HW_LINKER_SCRIPT is required")
    endif()

    set(startup_path "${PROJECT_SOURCE_DIR}/${HW_STARTUP_FILE}")
    set(linker_path "${PROJECT_SOURCE_DIR}/${HW_LINKER_SCRIPT}")
    if(NOT EXISTS "${startup_path}")
        message(FATAL_ERROR "Startup file not found: ${startup_path}")
    endif()
    if(NOT EXISTS "${linker_path}")
        message(FATAL_ERROR "Linker script not found: ${linker_path}")
    endif()

    add_executable(${target_name}.elf src/main.c ${startup_path})
    target_include_directories(${target_name}.elf PRIVATE ${PROJECT_SOURCE_DIR}/include)
    target_compile_definitions(${target_name}.elf PRIVATE HW_CORTEX_M=1)
    target_compile_features(${target_name}.elf PRIVATE c_std_11)

    set(cpu_flags -mcpu=${CORTEX_M_CPU} -mthumb)
    if(CORTEX_M_FPU AND NOT CORTEX_M_FPU STREQUAL "none")
        list(APPEND cpu_flags -mfpu=${CORTEX_M_FPU})
    endif()
    if(CORTEX_M_FLOAT_ABI)
        list(APPEND cpu_flags -mfloat-abi=${CORTEX_M_FLOAT_ABI})
    endif()

    target_compile_options(${target_name}.elf PRIVATE
        ${cpu_flags}
        -ffunction-sections
        -fdata-sections
        -Wall
        -Wextra
    )

    target_link_options(${target_name}.elf PRIVATE
        ${cpu_flags}
        -T${linker_path}
        -nostartfiles
        -Wl,--gc-sections
        -Wl,-Map=${CMAKE_CURRENT_BINARY_DIR}/${target_name}.map
    )

    add_custom_command(TARGET ${target_name}.elf POST_BUILD
        COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE_NAME:${target_name}.elf> ${target_name}.bin
        COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE_NAME:${target_name}.elf> ${target_name}.hex
        COMMAND ${CMAKE_SIZE} $<TARGET_FILE_NAME:${target_name}.elf>
        WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
        BYPRODUCTS
            ${CMAKE_CURRENT_BINARY_DIR}/${target_name}.bin
            ${CMAKE_CURRENT_BINARY_DIR}/${target_name}.hex
            ${CMAKE_CURRENT_BINARY_DIR}/${target_name}.map
        COMMENT "Generating Cortex-M firmware artifacts"
        VERBATIM
    )
endfunction()
