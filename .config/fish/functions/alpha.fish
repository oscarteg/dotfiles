function alpha --description 'Comment /alpha on the current branch PR to trigger an alpha release (--watch to follow the runs)'
    argparse h/help w/watch -- $argv; or return

    if set -q _flag_help
        echo "Usage: alpha [-w|--watch]"
        echo "  Comments /alpha on the current branch's PR."
        echo "  -w, --watch   follow the /alpha command and pre-release runs until they finish"
        return 0
    end

    if not command -q gh
        echo "Error: gh (GitHub CLI) is not installed" >&2
        return 1
    end

    # Find the PR associated with the current branch
    set -l pr_info (gh pr view --json number,headRefName --jq '.number, .headRefName' 2>/dev/null)
    set -l pr $pr_info[1]
    set -l branch $pr_info[2]

    if test -z "$pr"
        echo "Error: no open PR found for the current branch" >&2
        return 1
    end

    # Runs created from here on belong to this comment. Back off a few seconds
    # to absorb clock skew between this machine and GitHub.
    set -l since (date -u -v-10S +%Y-%m-%dT%H:%M:%SZ)

    echo "💬 Commenting /alpha on PR #$pr..."
    gh pr comment $pr --body '/alpha'; or return

    if not set -q _flag_watch
        echo "🚀 Triggered. Versions will be posted on PR #$pr when the build finishes."
        return 0
    end

    # Stage 1: the `/alpha command` run (issue_comment, runs on main), which
    # dispatches the pre-release workflow on this branch.
    echo "⏳ Waiting for the /alpha command run to start..."
    set -l command_run (__alpha_wait_for_run alpha_command.yml issue_comment main $since)
    or return
    gh run watch $command_run --exit-status --compact; or begin
        echo "❌ /alpha command failed: "(gh run view $command_run --json url --jq .url) >&2
        return 1
    end

    # Stage 2: the actual "Pre-release (alpha)" run on the PR branch.
    echo "⏳ Waiting for the pre-release run on $branch to start..."
    set -l release_run (__alpha_wait_for_run pre_release.yml workflow_dispatch $branch $since)
    or return
    gh run watch $release_run --exit-status --compact
    set -l run_status $status

    set -l url (gh run view $release_run --json url --jq .url)
    if test $run_status -eq 0
        echo "✅ Alpha release done: $url"
    else
        echo "❌ Alpha release failed: $url" >&2
    end
    return $run_status
end

# Poll until a run of <workflow> for <event> on <branch> created at or after
# <since> exists, then print its id. Gives up after ~2 minutes.
function __alpha_wait_for_run --argument-names workflow event branch since
    for attempt in (seq 40)
        set -l id (gh run list --workflow $workflow --event $event --branch $branch --limit 10 \
            --json databaseId,createdAt \
            --jq "[.[] | select(.createdAt >= \"$since\")] | last | .databaseId // empty" 2>/dev/null)
        if test -n "$id"
            echo $id
            return 0
        end
        sleep 3
    end
    echo "Error: no $workflow run appeared for $branch" >&2
    return 1
end
