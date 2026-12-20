
## Required before every merge

Run `bash quality/check.sh` in a disposable Linux checkout of the exact merge candidate with the test dependencies installed. Record the base and head SHAs, suite results, 10,000-client burst and recovery. Re-run after either ref changes. Stop on failure, missing evidence, unexpected overload or unresolved regressions. Never point tests at a deployed system. See `quality/README.md`.
