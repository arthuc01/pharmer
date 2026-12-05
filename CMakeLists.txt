cmake_minimum_required(VERSION 3.16)
project(PharmerPortable VERSION 0.1.0 LANGUAGES CXX)

include(CTest)

option(PHARMER_ENABLE_SERVER "Build the optional FastCGI web server" OFF)
option(PHARMER_USE_TCMALLOC "Enable tcmalloc memory telemetry" OFF)

# Match the upstream GNU C++98 language mode. The reference image builds a
# compatible JsonCpp release instead of changing language semantics.
set(CMAKE_CXX_STANDARD 98)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS ON)

set(PHARMER_BOOST_COMPONENTS
    chrono
    date_time
    filesystem
    iostreams
    serialization
    system
    thread
)
if(WIN32)
    list(APPEND PHARMER_BOOST_COMPONENTS nowide)
endif()
set(PHARMER_MIN_BOOST 1.45)
if(WIN32)
    set(PHARMER_MIN_BOOST 1.73)
endif()
find_package(Boost ${PHARMER_MIN_BOOST} REQUIRED COMPONENTS ${PHARMER_BOOST_COMPONENTS})
find_package(Eigen3 REQUIRED NO_MODULE)
find_package(PkgConfig REQUIRED)
find_package(Threads REQUIRED)
find_package(ZLIB REQUIRED)

# The source uses the Open Babel 2 API. Open Babel 3 is not compatible with
# this engine; the Windows build must use the pinned Open Babel 2.4.1 source.
set(PHARMER_OPENBABEL_PKG_CONFIG_MODULE "openbabel-2.0" CACHE STRING
    "Open Babel pkg-config module (openbabel-2.0 for the reference build)")
pkg_check_modules(OPENBABEL REQUIRED IMPORTED_TARGET
    ${PHARMER_OPENBABEL_PKG_CONFIG_MODULE})
find_path(PHARMER_OPENBABEL_INCLUDE_DIR openbabel/mol.h
    HINTS ${OPENBABEL_INCLUDE_DIRS}
    REQUIRED
)
pkg_check_modules(JSONCPP REQUIRED IMPORTED_TARGET jsoncpp)
set(PHARMER_JSONCPP_LIBRARY "" CACHE FILEPATH "Optional explicit JsonCpp library path")

set(PHARMER_DATABASE_ABI_TAG
    "${PROJECT_VERSION}|${CMAKE_SYSTEM_NAME}|${CMAKE_SYSTEM_PROCESSOR}|${CMAKE_CXX_COMPILER_ID}-${CMAKE_CXX_COMPILER_VERSION}|OpenBabel-${OPENBABEL_VERSION}")
configure_file(pharmer_build_config.h.in
    "${CMAKE_CURRENT_BINARY_DIR}/pharmer_build_config.h" @ONLY)

if(PHARMER_ENABLE_SERVER)
    find_package(CURL REQUIRED)
    find_path(FCGI_INCLUDE_DIR fcgio.h REQUIRED)
    find_library(FCGI_LIBRARY NAMES fcgi REQUIRED)
    find_library(FCGIXX_LIBRARY NAMES fcgi++ fcgi-plusplus REQUIRED)
    find_path(CGICC_INCLUDE_DIR cgicc/Cgicc.h REQUIRED)
    find_library(CGICC_LIBRARY NAMES cgicc REQUIRED)
endif()

if(PHARMER_USE_TCMALLOC OR PHARMER_ENABLE_SERVER)
    find_path(GPERFTOOLS_INCLUDE_DIR google/malloc_extension.h REQUIRED)
    find_library(GPERFTOOLS_LIBRARY NAMES tcmalloc_minimal REQUIRED)
endif()

# JsonCpp 1.7.x exports a reference-valued global that is unsafe as a shared
# library data symbol with this C++98-era client. Prefer its static archive.
if(PHARMER_JSONCPP_LIBRARY)
    set(PHARMER_JSONCPP_LINK ${PHARMER_JSONCPP_LIBRARY})
else()
    find_file(JSONCPP_STATIC_LIBRARY
        NAMES libjsoncpp.a jsoncpp_static.lib jsoncpp.lib
        HINTS ${JSONCPP_LIBRARY_DIRS}
    )
    if(JSONCPP_STATIC_LIBRARY)
        set(PHARMER_JSONCPP_LINK ${JSONCPP_STATIC_LIBRARY})
    else()
        message(FATAL_ERROR
            "A static JsonCpp library is required for this C++98 build. "
            "Set PHARMER_JSONCPP_LIBRARY to its full path."
        )
    endif()
endif()

set(PHARMER_SOURCES
    basis.cpp
    BoundingBox.cpp
    CommandLine2/CommandLine.cpp
    Corresponder.cpp
    Excluder.cpp
    main.cpp
    pharmarec.cpp
    pharmerdb.cpp
    PharmerQuery.cpp
    PMol.cpp
    QueryTripletFingerprint.cpp
    RMSD.cpp
    SphereGrid.cpp
    ThreePointData.cpp
    Triplet.cpp
    TripletFingerprint.cpp
    tripletmatching.cpp
    tinyxml/tinystr.cpp
    tinyxml/tinyxml.cpp
    tinyxml/tinyxmlerror.cpp
    tinyxml/tinyxmlparser.cpp
)

if(PHARMER_ENABLE_SERVER)
    list(APPEND PHARMER_SOURCES cgi.cpp PharmerServer.cpp)
endif()

add_executable(pharmer ${PHARMER_SOURCES})

target_include_directories(pharmer PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}"
    "${CMAKE_CURRENT_BINARY_DIR}"
    ${JSONCPP_INCLUDE_DIRS}
    ${PHARMER_OPENBABEL_INCLUDE_DIR}
)
target_compile_definitions(pharmer PRIVATE
    EIGEN_STACK_ALLOCATION_LIMIT=0
    BOOST_TIMER_ENABLE_DEPRECATED
)
if(PHARMER_ENABLE_SERVER)
    target_compile_definitions(pharmer PRIVATE PHARMER_ENABLE_SERVER)
    target_include_directories(pharmer PRIVATE "${FCGI_INCLUDE_DIR}" "${CGICC_INCLUDE_DIR}")
endif()
if(PHARMER_USE_TCMALLOC OR PHARMER_ENABLE_SERVER)
    target_compile_definitions(pharmer PRIVATE PHARMER_USE_TCMALLOC)
    target_include_directories(pharmer PRIVATE "${GPERFTOOLS_INCLUDE_DIR}")
endif()
target_link_libraries(pharmer PRIVATE
    Boost::chrono
    Boost::date_time
    Boost::filesystem
    Boost::iostreams
    Boost::serialization
    Boost::system
    Boost::thread
    Eigen3::Eigen
    ${PHARMER_JSONCPP_LINK}
    PkgConfig::OPENBABEL
    Threads::Threads
    ZLIB::ZLIB
)
if(WIN32)
    # Boost.Nowide needs C++11 and provides UTF-8 file and argument handling.
    set_property(TARGET pharmer PROPERTY CXX_STANDARD 11)
    target_link_libraries(pharmer PRIVATE Boost::nowide ws2_32)
    # Pharmer uses MinGW's standard C99 functions; suppress Open Babel 2's
    # legacy MSVC aliases to `_finite` and `_snprintf`.
    target_compile_definitions(pharmer PRIVATE
        HAVE_ISFINITE
        HAVE_SNPRINTF
        WIN32_LEAN_AND_MEAN
        NOMINMAX
    )
endif()

if(PHARMER_ENABLE_SERVER)
    target_link_libraries(pharmer PRIVATE CURL::libcurl "${FCGIXX_LIBRARY}"
        "${FCGI_LIBRARY}" "${CGICC_LIBRARY}")
endif()
if(PHARMER_USE_TCMALLOC OR PHARMER_ENABLE_SERVER)
    target_link_libraries(pharmer PRIVATE "${GPERFTOOLS_LIBRARY}")
endif()

install(TARGETS pharmer RUNTIME DESTINATION bin)

if(BUILD_TESTING)
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    add_executable(test_direction_mask tests/test_direction_mask.cpp)
    add_test(NAME direction_mask COMMAND test_direction_mask)
    add_executable(test_spatial_index_corruption tests/test_spatial_index_corruption.cpp)
    target_include_directories(test_spatial_index_corruption PRIVATE
        "${CMAKE_CURRENT_SOURCE_DIR}"
        "${CMAKE_CURRENT_BINARY_DIR}"
        ${JSONCPP_INCLUDE_DIRS}
        ${PHARMER_OPENBABEL_INCLUDE_DIR}
    )
    target_compile_definitions(test_spatial_index_corruption PRIVATE
        EIGEN_STACK_ALLOCATION_LIMIT=0
        BOOST_TIMER_ENABLE_DEPRECATED
    )
    target_link_libraries(test_spatial_index_corruption PRIVATE Eigen3::Eigen)
    if(WIN32)
        target_compile_definitions(test_spatial_index_corruption PRIVATE
            HAVE_ISFINITE HAVE_SNPRINTF WIN32_LEAN_AND_MEAN NOMINMAX
        )
    endif()
    add_test(
        NAME reference_cli
        COMMAND ${CMAKE_COMMAND} -E env
            "PHARMER_EXECUTABLE=$<TARGET_FILE:pharmer>"
            "PHARMER_SPATIAL_CORRUPTOR=$<TARGET_FILE:test_spatial_index_corruption>"
            "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_reference_cli.py"
    )
    add_test(
        NAME python_api
        COMMAND ${CMAKE_COMMAND} -E env
            "PHARMER_EXECUTABLE=$<TARGET_FILE:pharmer>"
            "PYTHONPATH=${CMAKE_CURRENT_SOURCE_DIR}"
            "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_python_api.py"
    )
    add_test(
        NAME benchmark_harness
        COMMAND ${Python3_EXECUTABLE}
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_benchmark_harness.py"
    )
    add_test(
        NAME benchmark_query_preparation
        COMMAND ${Python3_EXECUTABLE}
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_prepare_chembl_benchmark_queries.py"
    )
    add_test(
        NAME windows_package_licenses
        COMMAND ${Python3_EXECUTABLE}
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_package_windows.py"
    )
endif()
