#include "../DirectionMask.h"

#include <cassert>

int main()
{
	const unsigned long long bit32 = 1ULL << 32;
	assert(directionMaskContains(bit32, 32));
	assert(!directionMaskContains(bit32, 31));
	assert(directionMaskContains(1ULL << 1, 1));
	assert(!directionMaskContains(0, 1));
	assert(!directionMaskContains(bit32, 64));
	return 0;
}
