# Agent notes

- `*.rk` files are [Renk](https://github.com/scarf005/renk) scripts: an indentation-based syntax for Rust
  ([docs](https://scarf005.github.io/renk/), [scripts](https://scarf005.github.io/renk/scripts.html)). Read the
  syntax docs and an existing `*.rk` script before you write one.
- A script starts with `#!/usr/bin/env -S renk script` and keeps its dependencies in the `---` frontmatter
  (`renk add FILE.rk CRATE`). Use `clap` derive for arguments.
- Write format strings with inline expressions (`"{args.join(\" \")}: {err}"`), never `{}` with arguments. `renk fmt`
  turns a `format!` nested in a placeholder back into `{}`; bind it to a `let` first.
- `renk transpile FILE.rk` prints the generated Rust. `renk test` covers only Cargo packages; run script tests with
  `just test-rk`.
- `just fmt` formats, `just test` runs every test, `just install` links scripts into `~/.local/bin`.
