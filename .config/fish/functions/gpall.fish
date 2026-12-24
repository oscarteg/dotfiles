function gpall --description 'git pull in every child directory that is a git repo'
    set -l root .
    if set -q argv[1]
        set root $argv[1]
    end

    for dir in $root/*/
        test -e $dir.jj; and continue
        test -e $dir.git; or continue

        set_color --bold blue
        echo "==> "(basename $dir)
        set_color normal
        git -C $dir pull --ff-only
    end
end
