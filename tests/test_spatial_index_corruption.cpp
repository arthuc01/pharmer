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

	GeoKDPageNode& root = page.nodes[1];
	root.box.minx = root.box.miny = root.box.minz = 0;
	root.box.maxx = root.box.maxy = root.box.maxz = USHRT_MAX;
	if (std::string(argv[2]) == "split-type")
		root.splitType = static_cast<SplitType>(99);
	else if (std::string(argv[2]) == "split-boundary")
		root.splitType = SplitXFixed;
	else
		return 6;
	root.splitVal = USHRT_MAX / 2;
	root.splitData = ULLONG_MAX;

	file.seekp(sizeof(GeoKDPage));
	file.write(reinterpret_cast<const char *>(&page), sizeof(page));
	return file ? 0 : 5;
}
