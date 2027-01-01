# Build notes

The first Android compile failed because the upstream core defines `gbaWidth` as a preprocessor macro. The memory-search overlay now consistently uses `gbaMemoryValueWidth` instead. This commit triggers another full Android verification build.
