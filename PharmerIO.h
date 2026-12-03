/*
Pharmer: Efficient and Exact 3D Pharmacophore Search
Copyright (C) 2011  David Ryan Koes and the University of Pittsburgh

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License
as published by the Free Software Foundation; either version 2
of the License, or (at your option) any later version.
*/

#ifndef PHARMER_IO_H_
#define PHARMER_IO_H_

#include <cstdio>
#include <string>
#include <boost/filesystem.hpp>
#ifndef _WIN32
#include <sys/types.h>
#endif
#ifdef _WIN32
#include <boost/nowide/cstdio.hpp>
#include <boost/nowide/fstream.hpp>
namespace PharmerIO
{
typedef boost::nowide::ifstream ifstream;
typedef boost::nowide::ofstream ofstream;
}
#else
#include <fstream>
namespace PharmerIO
{
typedef std::ifstream ifstream;
typedef std::ofstream ofstream;
}
#endif

// Open a filesystem path without losing non-ASCII characters on Windows.
inline FILE *pharmerFopen(const boost::filesystem::path& path, const char *mode)
{
#ifdef _WIN32
	return boost::nowide::fopen(path.string().c_str(), mode);
#else
	return fopen(path.string().c_str(), mode);
#endif
}

inline long long pharmerFtell(FILE *file)
{
#ifdef _WIN32
	return _ftelli64(file);
#else
	return static_cast<long long>(ftello(file));
#endif
}

inline int pharmerFseek(FILE *file, long long offset, int origin)
{
#ifdef _WIN32
	return _fseeki64(file, offset, origin);
#else
	return fseeko(file, static_cast<off_t>(offset), origin);
#endif
}

#endif
