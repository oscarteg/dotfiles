# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

Personal development environment for macOS and Omarchy.

## Setup and Installation

The primary installation method is through the `bootstrap.sh` script:
```bash
./bootstrap.sh <host>
```

See README.md for local profile selection, link adoption and sync safety.

## Key Configuration Files

- `.tmux.conf` - tmux configuration with Ctrl+A prefix and vim-style navigation
- `.aerospace.toml` - AeroSpace tiling window manager configuration
- `.config/nvim/` - Neovim configuration using LazyVim framework
- `.gitconfig` - Git configuration
- `.macos` - macOS system preferences script
- `.config/mise/config.toml` - pinned shared tools; platform packages live under `platforms/` and `hosts/`

## Neovim Configuration Structure

The Neovim setup uses LazyVim as the base configuration:
- `init.lua` - Entry point that bootstraps lazy.nvim
- `lua/config/` - Core LazyVim configuration (autocmds, keymaps, options)
- `lua/plugins/` - Custom plugin configurations and overrides
- `lua/overseer/template/user/` - Custom task templates for C++ builds and script execution

## Development Workflow

Run `python3 -B -m unittest discover -s tests -v` for sync changes.
1. Edit configuration files directly
2. Test changes in the respective applications
3. Run `dots doctor` to check for drift before applying changes

## Architecture Notes

- The repository follows a standard dotfiles structure with hidden files in the root
- Neovim configuration follows LazyVim conventions with plugin overrides in `lua/plugins/`
- Configuration files are designed to be symlinked or copied to home directory
- AeroSpace provides tiling window management for macOS
