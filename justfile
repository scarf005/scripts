bin := env("HOME") / ".local/bin"
skip := "LICENSE justfile tmp-rm.rs tests"

# Link every script into ~/.local/bin; refuse to replace a file that differs from the repo copy
install:
    #!/usr/bin/env bash
    set -eu
    for f in *; do
        [[ " {{skip}} " == *" $f "* ]] && continue
        dst="{{bin}}/$f"
        if [[ -e "$dst" && ! -L "$dst" ]] && ! cmp -s "$f" "$dst"; then
            echo "skip $dst: differs from $PWD/$f" >&2
            continue
        fi
        ln -sfn "$PWD/$f" "$dst"
    done

# Build the static tmp-rm binary and install it into ~/.local/bin
tmp-rm:
    env -u RUSTC_WRAPPER cargo +nightly -Zscript build --release --target x86_64-unknown-linux-musl --target-dir ~/.cache/tmp-rm-build --manifest-path tmp-rm.rs
    install -m 755 ~/.cache/tmp-rm-build/x86_64-unknown-linux-musl/release/tmp-rm {{bin}}/tmp-rm

# Run the tmp-rm tests and the tests of every renk and Python script that has them
test: test-rk test-py
    env -u RUSTC_WRAPPER cargo +nightly -Zscript test --target-dir ~/.cache/tmp-rm-build --manifest-path tmp-rm.rs

# Run the tests of the renk scripts (renk test only covers Cargo packages)
test-rk:
    #!/usr/bin/env bash
    set -eu
    dir=~/.cache/renk-test
    mkdir -p "$dir"
    for f in $(rg -l '^#\[cfg\(test\)\]' *.rk); do
        renk transpile "$f" > "$dir/${f%.rk}.rs"
        env -u RUSTC_WRAPPER cargo +nightly -Zscript test -q --target-dir "$dir/target" --manifest-path "$dir/${f%.rk}.rs"
    done

# Run the tests of the Python scripts
test-py:
    python3 -B -m unittest discover -s tests -p 'test_*.py'

# Format the Rust and renk scripts
fmt:
    rustfmt +nightly --edition 2024 tmp-rm.rs
    for f in *.rk; do renk fmt "$f" -o "$f"; done
