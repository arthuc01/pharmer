cmake_minimum_required(VERSION 3.16)
project(PharmerPortable VERSION 0.1.0 LANGUAGES CXX)

include(CTest)

# Match the upstream GNU C++98 language mode. The reference image builds a
# compatible JsonCpp release instead of changing language semantics.
set(CMAKE_CXX_STANDARD 98)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS ON)

find_package(Boost 1.45 REQUIRED COMPONENTS
    chrono
    date_time
    filesystem
    iostreams
    serialization
    system
    thread
)
find_package(CURL REQUIRED)
find_package(Eigen3 3.2 REQUIRED NO_MODULE)
find_package(PkgConfig REQUIRED)
find_package(Threads REQUIRED)
find_package(ZLIB REQUIRED)

# The reference source uses the Open Babel 2 API. Open Babel 3 is not accepted
# here until its feature perception and I/O behavior have been validated.
pkg_check_modules(OPENBABEL REQUIRED IMPORTED_TARGET openbabel-2.0)
pkg_check_modules(JSONCPP REQUIRED IMPORTED_TARGET jsoncpp)
set(PHARMER_JSONCPP_LIBRARY "" CACHE FILEPATH "Optional explicit JsonCpp library path")

find_path(FCGI_INCLUDE_DIR fcgio.h REQUIRED)
find_library(FCGI_LIBRARY NAMES fcgi REQUIRED)
find_library(FCGIXX_LIBRARY NAMES fcgi++ fcgi-plusplus REQUIRED)
find_path(CGICC_INCLUDE_DIR cgicc/Cgicc.h REQUIRED)
find_library(CGICC_LIBRARY NAMES cgicc REQUIRED)
find_path(GPERFTOOLS_INCLUDE_DIR google/malloc_extension.h REQUIRED)
find_library(GPERFTOOLS_LIBRARY NAMES tcmalloc_minimal REQUIRED)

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

add_executable(pharmer
    basis.cpp
    BoundingBox.cpp
    cgi.cpp
    CommandLine2/CommandLine.cpp
    Corresponder.cpp
    Excluder.cpp
    main.cpp
    pharmarec.cpp
    pharmerdb.cpp
    PharmerQuery.cpp
    PharmerServer.cpp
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

target_include_directories(pharmer PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}"
    ${JSONCPP_INCLUDE_DIRS}
    "${FCGI_INCLUDE_DIR}"
    "${CGICC_INCLUDE_DIR}"
    "${GPERFTOOLS_INCLUDE_DIR}"
)
target_compile_definitions(pharmer PRIVATE EIGEN_STACK_ALLOCATION_LIMIT=0)
target_link_libraries(pharmer PRIVATE
    Boost::chrono
    Boost::date_time
    Boost::filesystem
    Boost::iostreams
    Boost::serialization
    Boost::system
    Boost::thread
    CURL::libcurl
    Eigen3::Eigen
    ${PHARMER_JSONCPP_LINK}
    PkgConfig::OPENBABEL
    Threads::Threads
    ZLIB::ZLIB
    "${FCGIXX_LIBRARY}"
    "${FCGI_LIBRARY}"
    "${CGICC_LIBRARY}"
    "${GPERFTOOLS_LIBRARY}"
)

install(TARGETS pharmer RUNTIME DESTINATION bin)

if(BUILD_TESTING)
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    add_test(
        NAME reference_cli
        COMMAND ${CMAKE_COMMAND} -E env
            "PHARMER_EXECUTABLE=$<TARGET_FILE:pharmer>"
            "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_reference_cli.py"
    )
endif()
