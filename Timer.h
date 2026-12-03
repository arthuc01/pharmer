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
 * Timer.h
 *
 *  Created on: Jan 19, 2010
 *      Author: dkoes
 *
 *      My own class for  timing things.  Modeled after boost timer, but
 *      actually measures wall clock time.
 */

#ifndef TIMER_H_
#define TIMER_H_

#include <cmath>
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#ifdef AddAtom
#undef AddAtom
#endif
#else
#include <sys/times.h>
#include <sys/time.h>
#include <unistd.h>
#endif
using namespace std;

class Timer
{
	#ifdef _WIN32
	LARGE_INTEGER frequency;
	LARGE_INTEGER startwall;
	FILETIME startKernel;
	FILETIME startUser;
	#else
	struct tms start;
	struct timeval startwall;
	const unsigned long ticks;
	#endif
	//total all the times fields
	#ifndef _WIN32
	clock_t total(const struct tms& x) const
	{
		return x.tms_cstime+x.tms_cutime+x.tms_stime+x.tms_utime;
	}
	#else
	static unsigned long long fileTimeTicks(const FILETIME& t)
	{
		ULARGE_INTEGER value;
		value.LowPart = t.dwLowDateTime;
		value.HighPart = t.dwHighDateTime;
		return value.QuadPart;
	}
	void updateCpuStart()
	{
		FILETIME creation, exitTime;
		GetProcessTimes(GetCurrentProcess(), &creation, &exitTime, &startKernel, &startUser);
	}
	#endif

	#ifndef _WIN32
	//compute diff in seconds
	double timevalDifF(const struct timeval& start, const struct timeval& end) const
	{
		double s = (double(start.tv_sec) *1000000 + start.tv_usec)/1000000.0;
		double e = (double(end.tv_sec) *1000000 + end.tv_usec)/1000000.0;
		return e - s;
	}
	#endif

public:
	#ifdef _WIN32
	Timer()
	#else
	Timer(): ticks(sysconf(_SC_CLK_TCK))
	#endif
	{
	#ifdef _WIN32
		QueryPerformanceFrequency(&frequency);
		QueryPerformanceCounter(&startwall);
		updateCpuStart();
	#else
		times(&start);
		gettimeofday(&startwall, NULL);
	#endif
	}

	void restart()
	{
	#ifdef _WIN32
		QueryPerformanceCounter(&startwall);
		updateCpuStart();
	#else
		times(&start);
		gettimeofday(&startwall, NULL);
	#endif
	}

	double elapsed() const // return elapsed wall clock time in seconds
	{
	#ifdef _WIN32
		LARGE_INTEGER now;
		QueryPerformanceCounter(&now);
		return roundf(100.0 * (double)(now.QuadPart - startwall.QuadPart) / frequency.QuadPart) / 100.0;
	#else
		struct timeval now;
		gettimeofday(&now, NULL);
		//round result for pretty printing..
		return roundf(100*timevalDifF(startwall, now))/100.0;
	#endif
	}


	double elapsedProcess() const // return time spent in this process (or children)
	{
	#ifdef _WIN32
		FILETIME creation, exitTime, kernel, user;
		GetProcessTimes(GetCurrentProcess(), &creation, &exitTime, &kernel, &user);
		return (double)(fileTimeTicks(kernel) - fileTimeTicks(startKernel) + fileTimeTicks(user) - fileTimeTicks(startUser)) / 10000000.0;
	#else
		struct tms now;
		times(&now);

		return ((double)(total(now)-total(start))) / ticks;
	#endif
	}


	double elapsedUser() const //return elapsed user time in seconds for this process
	{
	#ifdef _WIN32
		FILETIME creation, exitTime, kernel, user;
		GetProcessTimes(GetCurrentProcess(), &creation, &exitTime, &kernel, &user);
		return (double)(fileTimeTicks(user) - fileTimeTicks(startUser)) / 10000000.0;
	#else
		struct tms now;
		times(&now);

		return (double(now.tms_utime-start.tms_utime))/ticks;
	#endif
	}

	double elapsedSystem() const //return elapsed system time in seconds for this process
	{
	#ifdef _WIN32
		FILETIME creation, exitTime, kernel, user;
		GetProcessTimes(GetCurrentProcess(), &creation, &exitTime, &kernel, &user);
		return (double)(fileTimeTicks(kernel) - fileTimeTicks(startKernel)) / 10000000.0;
	#else
		struct tms now;
		times(&now);

		return (double(now.tms_stime-start.tms_stime))/ticks;
	#endif
	}
};


#endif /* TIMER_H_ */
