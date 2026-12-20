set -gx EDITOR nvim
set -gx INITIAL_QUERY ""
set -gx RG_PREFIX "rg --column --line-number --no-heading --color=always --smart-case "
set -gx FZF_DEFAULT_COMMAND "$RG_PREFIX '$INITIAL_QUERY'" \
    fzf --bind "change:reload:$RG_PREFIX {q} || true" \
    --ansi --disabled --query "$INITIAL_QUERY" \
    --height=50% --layout=reverse

# User scripts
fish_add_path $HOME/.local/bin

function omo --wraps $HOME/.local/bin/omo
    env NODE_EXTRA_CA_CERTS=/etc/ssl/cert.pem $HOME/.local/bin/omo $argv
end

# Cargo
fish_add_path $HOME/.cargo/bin
fish_add_path $HOME/.cargo/composer/bin
# source $HOME/.cargo/env

# Flutter
fish_add_path $HOME/Developer/libraries/flutter/bin
fish_add_path $HOME/.pub-cache/bin

# Remove greeting
set -e fish_greeting

# Golang
set -x GOPATH $HOME/go
fish_add_path $GOPATH/bin

# Default clang
set -gx CC clang
set -gx CFLAGS -std=c17 -Wall -Wextra

# Default clang++
set -gx CXX clang++
set -gx CXXFLAGS -std=c++17 -Wall -Wextra
for profile in platform host local
    set -l file "$HOME/.config/dots/$profile.fish"
    test -f "$file"; and source "$file"
end

set -gx KERL_CONFIGURE_OPTIONS "--without-javac --without-jinterface --without-odbc --without-hipe"

# tabtab source for packages
# uninstall by removing these lines
[ -f ~/.config/tabtab/fish/__tabtab.fish ]; and . ~/.config/tabtab/fish/__tabtab.fish; or true

# Added by zoxide installer
type -q zoxide; and zoxide init fish | source

# Set up fzf key bindings
type -q fzf; and fzf --fish | source

######
# DPG - Entertainment
###### 
# Direnv
type -q direnv; and direnv hook fish | source
fish_add_path $HOME/.mix/escripts

# Ghostty configuration
# 
# 
# Set cursor style based on vi mode
#
function fish_vi_cursor --on-variable fish_bind_mode
    switch $fish_bind_mode
        case default
            echo -en "\e[2 q" # block cursor
        case insert
            echo -en "\e[6 q" # line cursor
        case visual
            echo -en "\e[2 q" # block cursor
    end
end

# jj VSC
type -q jj; and jj util completion fish | source

# Mise 
type -q mise; and mise activate fish | source
