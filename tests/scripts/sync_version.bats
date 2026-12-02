#!/usr/bin/env bats
# Tests for scripts/sync-version, which fails a release whose version in
# httpx/__version__.py differs from the latest one in CHANGELOG.md.

setup() {
    cd "$BATS_TEST_TMPDIR" || exit 1
    mkdir -p scripts httpx
    cp "$BATS_TEST_DIRNAME/../../scripts/sync-version" scripts/
    cat >CHANGELOG.md <<'CHANGELOG'
# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## 1.2.3 (1 January, 2030)

* Bump httpcore to 1.0.9.

## 1.2.2 (1 December, 2029)
CHANGELOG
}

write_version() {
    printf '__title__ = "httpx"\n__version__ = "%s"\n' "$1" >httpx/__version__.py
}

@test "passes when the versions match" {
    write_version 1.2.3
    run scripts/sync-version
    [ "$status" -eq 0 ]
    [[ "$output" == *"CHANGELOG_VERSION: 1.2.3"* ]]
    [[ "$output" == *"VERSION: 1.2.3"* ]]
}

@test "fails when __version__.py is behind the changelog" {
    write_version 1.2.2
    run scripts/sync-version
    [ "$status" -eq 1 ]
    [[ "$output" == *"does not match"* ]]
}

@test "reads pre-release versions whole" {
    sed -i.bak 's/^## 1.2.3 /## 1.2.4-beta.1 /' CHANGELOG.md
    write_version 1.2.4-beta.1
    run scripts/sync-version
    [ "$status" -eq 0 ]
    [[ "$output" == *"CHANGELOG_VERSION: 1.2.4-beta.1"* ]]
}
