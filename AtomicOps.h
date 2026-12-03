/*
Pharmer: Efficient and Exact 3D Pharmacophore Search
Copyright (C) 2011  David Ryan Koes and the University of Pittsburgh

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License as published by
the Free Software Foundation; either version 2 of the License, or
(at your option) any later version.
*/

#ifndef PHARMER_ATOMIC_OPS_H_
#define PHARMER_ATOMIC_OPS_H_

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#ifdef AddAtom
#undef AddAtom
#endif

namespace PharmerAtomic
{
inline unsigned fetchAdd(volatile unsigned *value, unsigned amount)
{
	return static_cast<unsigned>(InterlockedExchangeAdd(
			reinterpret_cast<volatile LONG *>(value), static_cast<LONG>(amount)));
}

inline unsigned fetchSub(volatile unsigned *value, unsigned amount)
{
	return static_cast<unsigned>(InterlockedExchangeAdd(
			reinterpret_cast<volatile LONG *>(value), -static_cast<LONG>(amount)));
}

inline int fetchAdd(volatile int *value, int amount)
{
	return static_cast<int>(InterlockedExchangeAdd(
			reinterpret_cast<volatile LONG *>(value), static_cast<LONG>(amount)));
}

inline int fetchSub(volatile int *value, int amount)
{
	return static_cast<int>(InterlockedExchangeAdd(
			reinterpret_cast<volatile LONG *>(value), -static_cast<LONG>(amount)));
}

inline unsigned testAndSet(volatile unsigned *value, unsigned desired)
{
	return static_cast<unsigned>(InterlockedExchange(
			reinterpret_cast<volatile LONG *>(value), static_cast<LONG>(desired)));
}

inline bool compareExchange(volatile int *value, int desired, int expected)
{
	return InterlockedCompareExchange(
			reinterpret_cast<volatile LONG *>(value), static_cast<LONG>(desired),
			static_cast<LONG>(expected)) == static_cast<LONG>(expected);
}

inline void release(volatile unsigned *value, unsigned replacement)
{
	InterlockedExchange(reinterpret_cast<volatile LONG *>(value),
			static_cast<LONG>(replacement));
}

inline void fence()
{
	MemoryBarrier();
}
}
#else
namespace PharmerAtomic
{
inline unsigned fetchAdd(volatile unsigned *value, unsigned amount)
{
	return __sync_fetch_and_add(value, amount);
}

inline unsigned fetchSub(volatile unsigned *value, unsigned amount)
{
	return __sync_fetch_and_sub(value, amount);
}

inline int fetchAdd(volatile int *value, int amount)
{
	return __sync_fetch_and_add(value, amount);
}

inline int fetchSub(volatile int *value, int amount)
{
	return __sync_fetch_and_sub(value, amount);
}

inline unsigned testAndSet(volatile unsigned *value, unsigned desired)
{
	return __sync_lock_test_and_set(value, desired);
}

inline bool compareExchange(volatile int *value, int desired, int expected)
{
	return __sync_bool_compare_and_swap(value, expected, desired);
}

inline void release(volatile unsigned *value, unsigned replacement)
{
	__sync_lock_release(value);
	(void) replacement;
}

inline void fence()
{
	__sync_synchronize();
}
}
#endif

#endif
