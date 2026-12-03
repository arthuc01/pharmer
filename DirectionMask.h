#ifndef PHARMER_DIRECTIONMASK_H
#define PHARMER_DIRECTIONMASK_H

#include <limits>

inline bool directionMaskContains(unsigned long long mask, unsigned direction)
{
	return direction < std::numeric_limits<unsigned long long>::digits
			&& (mask & (1ULL << direction)) != 0;
}

#endif
