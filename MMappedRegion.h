/*
Pharmer: Efficient and Exact 3D Pharmacophore Search
Copyright (C) 2011  David Ryan Koes and the University of Pittsburgh

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License
as published by the Free Software Foundation; either version 2
of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program; if not, write to the Free Software
Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301, USA.
*/

/*
 * MMappedRegion.h
 *
 *  Created on: Aug 2, 2010
 *      Author: dkoes
 */

#ifndef MMAPPEDREGION_H_
#define MMAPPEDREGION_H_
#include <iostream>
#include <cstdio>
#include <boost/filesystem.hpp>
#include <string>

#ifdef _WIN32
#include <windows.h>
#else
#include <sys/types.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#endif

using namespace std;

//a memory mapped file viewed as an array of T
template<class T>
class MMappedRegion
{
	T *data;
	unsigned long long size;
#ifdef _WIN32
	HANDLE fileHandle;
	HANDLE mappingHandle;
#endif

	void unmap()
	{
#ifdef _WIN32
		if (data != NULL)
			UnmapViewOfFile(data);
		data = NULL;
		if (mappingHandle != NULL)
			CloseHandle(mappingHandle);
		mappingHandle = NULL;
		if (fileHandle != INVALID_HANDLE_VALUE)
			CloseHandle(fileHandle);
		fileHandle = INVALID_HANDLE_VALUE;
#else
		if (data != NULL)
			munmap(data, static_cast<size_t>(size));
		data = NULL;
#endif
		size = 0;
	}

	//sorry, can't copy these
	MMappedRegion(const MMappedRegion& rhs)
	{
		abort();
	}
public:
	MMappedRegion() :
		data(NULL), size(0)
#ifdef _WIN32
		, fileHandle(INVALID_HANDLE_VALUE), mappingHandle(NULL)
#endif
	{
	}

	MMappedRegion(const boost::filesystem::path& fname, bool readOnly) :
		data(NULL), size(0)
#ifdef _WIN32
		, fileHandle(INVALID_HANDLE_VALUE), mappingHandle(NULL)
#endif
	{
		map(fname, readOnly);
	}

	~MMappedRegion()
	{
		unmap();
	}

	//creating mapping to filename fname
	//readOnly should be set if only for reading
	void map(const boost::filesystem::path& fname, bool readOnly,
			bool sequential=true, bool populate=false, bool readonce=false)
	{
		unmap();
		if (boost::filesystem::file_size(fname) == 0)
			return;
		size = boost::filesystem::file_size(fname);
#ifdef _WIN32
		fileHandle = CreateFileW(fname.native().c_str(),
				readOnly ? GENERIC_READ : (GENERIC_READ | GENERIC_WRITE),
				FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL,
				OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
		if (fileHandle == INVALID_HANDLE_VALUE)
		{
			cerr << "Unable to open mapped file (Windows error " << GetLastError()
					<< "): " << fname.string() << "\n";
			abort();
		}
		DWORD protect = readOnly ? PAGE_READONLY : PAGE_READWRITE;
		mappingHandle = CreateFileMappingW(fileHandle, NULL, protect,
				static_cast<DWORD>(size >> 32), static_cast<DWORD>(size & 0xffffffff),
				NULL);
		if (mappingHandle == NULL)
		{
			cerr << "Unable to create file mapping (Windows error " << GetLastError()
					<< "): " << fname.string() << "\n";
			unmap();
			abort();
		}
		DWORD access = readOnly ? FILE_MAP_READ : FILE_MAP_ALL_ACCESS;
		data = static_cast<T *>(MapViewOfFile(mappingHandle, access, 0, 0, 0));
		if (data == NULL)
		{
			cerr << "Unable to map file view (Windows error " << GetLastError()
					<< "): " << fname.string() << "\n";
			unmap();
			abort();
		}
#else
		unsigned flags = readOnly ? O_RDONLY : O_RDWR;
		int fd = open(fname.string().c_str(), flags);
		if(fd < 0)
		{
			perror(fname.string().c_str());
			abort();
		};
#ifdef POSIX_FADV_SEQUENTIAL
		if(sequential)
			posix_fadvise(fd, 0,0,POSIX_FADV_SEQUENTIAL);
#endif
#ifdef POSIX_FADV_NOREUSE
		if(readonce)
			posix_fadvise(fd, 0, 0, POSIX_FADV_NOREUSE);
#endif
		flags = readOnly ? PROT_READ : (PROT_READ | PROT_WRITE);
		int mapFlags = (readOnly ? MAP_PRIVATE : MAP_SHARED);
#ifdef MAP_POPULATE
		if (populate)
			mapFlags |= MAP_POPULATE;
#else
		(void) populate;
#endif
		data = static_cast<T *>(mmap(NULL, static_cast<size_t>(size), flags,
				mapFlags, fd, 0));
		int mapError = (data == MAP_FAILED);
		close(fd);
		if (mapError)
		{
			perror("mmap  failed: ");
			data = NULL;
			size = 0;
			abort();
		}
#endif
		(void) sequential;
		(void) readonce;
	}
	T& operator[](unsigned long long i)
	{
		return data[i];
	}
	const T& operator[](unsigned long long i) const
	{
		return data[i];
	}
	unsigned long long length() const
	{
		assert(size % sizeof(T) == 0);
		return size / sizeof(T);
	}
	T* begin()
	{
		return data;
	}
	T* end()
	{
		return data + length();
	}
	void sync() //flush back to disk
	{
#ifdef _WIN32
		if (data != NULL)
		{
			FlushViewOfFile(data, 0);
			if (fileHandle != INVALID_HANDLE_VALUE)
				FlushFileBuffers(fileHandle);
		}
#else
		msync(data, size, MS_SYNC);
#endif
	}
};

#endif /* MMAPPEDREGION_H_ */
