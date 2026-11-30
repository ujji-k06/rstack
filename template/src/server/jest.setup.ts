// Jest gives every spec file fresh copies of its modules, roblox-ts's RuntimeLib included.
// Each copy registers what it imports in _G and refuses modules another copy registered
// ("multiple TS runtimes"), so clear those entries before each spec file.
const registry = _G as unknown as Map<unknown, unknown>;
for (const [key] of registry) {
	if (typeIs(key, "Instance")) registry.delete(key);
}

// Jest requires every module to return exactly one value.
export = undefined;
