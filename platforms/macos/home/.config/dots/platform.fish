set -l prefix /opt/homebrew
test -d "$prefix"; or set prefix /usr/local
fish_add_path "$prefix/bin" "$prefix/sbin" "$prefix/opt/ruby/bin" \
    "$prefix/opt/llvm/bin" "$prefix/opt/openjdk/bin" "$HOME/.orbstack/bin"
set -gx CXXFLAGS -std=c++17 -stdlib=libc++ -Wall -Wextra
set -gx LDFLAGS "-L$prefix/lib"
set -gx CPPFLAGS "-I$prefix/include"
set -gx CPATH "$prefix/include"
set -gx LIBRARY_PATH "$prefix/lib"
