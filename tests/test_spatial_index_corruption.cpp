/* Build a malformed index root using Pharmer's active compiler layout. */

#include "pharmerdb.h"

#include <fstream>
#include <string>

int main(int argc, char **argv)
{
	if (argc != 3)
		return 2;

	std::fstream file(argv[1], std::ios::in | std::ios::out | std::ios::binary);
	if (!file)
		return 3;

	GeoKDPage page;
	file.seekg(sizeof(GeoKDPage)); // page zero is reserved; page one is root
	file.read(reinterpret_cast<char *>(&page), sizeof(page));
	if (!file)
		return 4;

	const std::string corruption(argv[2]);
	if (corruption == "split-type" || corruption == "split-boundary")
	{
		GeoKDPageNode& root = page.nodes[1];
		root.box.minx = root.box.miny = root.box.minz = 0;
		root.box.maxx = root.box.maxy = root.box.maxz = USHRT_MAX;
		if (corruption == "split-type")
			root.splitType = static_cast<SplitType>(99);
		else
			root.splitType = SplitXFixed;
		root.splitVal = USHRT_MAX / 2;
		root.splitData = ULLONG_MAX;
	}
	else if (corruption == "page-reference" || corruption == "page-cycle")
	{
		for (unsigned i = 0; i < SPLITS_PER_GEOPAGE; ++i)
		{
			if (page.nextPages[i] != 0)
				page.nextPages[i] = corruption == "page-reference" ? ULLONG_MAX : 1;
		}
	}
	else
		return 6;

	file.seekp(sizeof(GeoKDPage));
	file.write(reinterpret_cast<const char *>(&page), sizeof(page));
	return file ? 0 : 5;
}
