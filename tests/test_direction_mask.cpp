#include "../DirectionMask.h"

#define CHECK(condition) do { if (!(condition)) return 1; } while (0)

int main()
{
	// The sphere grid has 33 valid direction IDs (0 through 32). Exercise
	// every bit individually, including the historical 32-bit shift boundary.
	for (unsigned direction = 0; direction <= 32; ++direction)
	{
		const unsigned long long mask = 1ULL << direction;
		for (unsigned candidate = 0; candidate < 64; ++candidate)
			CHECK(directionMaskContains(mask, candidate) ==
					(candidate == direction));
	}

	const unsigned long long combined = (1ULL << 0) | (1ULL << 17) | (1ULL << 32);
	CHECK(directionMaskContains(combined, 0));
	CHECK(directionMaskContains(combined, 17));
	CHECK(directionMaskContains(combined, 32));
	CHECK(!directionMaskContains(combined, 16));
	CHECK(!directionMaskContains(combined, 33));
	CHECK(!directionMaskContains(combined, 64));
	CHECK(!directionMaskContains(0, 0));
	return 0;
}
