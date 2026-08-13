from codex_task_board.registry import slugify
from codex_task_board.models import WorktreeSnapshot
from codex_task_board.codex_meta import CodexThread, score_thread
from codex_task_board.git_scan import _parse_ahead_behind


def test_slugify():
    assert slugify("Sea Craft / Home UI") == "sea-craft-home-ui"


def test_parse_ahead_behind():
    ahead, behind = _parse_ahead_behind("## home-ui...origin/home-ui [ahead 1, behind 2]")
    assert ahead == 1
    assert behind == 2


def test_score_thread_prefers_path_and_branch():
    snap = WorktreeSnapshot(
        path="/Users/me/code/seaflow/worktrees/sea-craft-next-home-ui",
        repo="sea-craft-next",
        repo_root="/Users/me/code/seaflow/sea-craft-next",
        branch="home-ui",
        detached=False,
        dirty=True,
        dirty_count=2,
        ahead=0,
        behind=0,
        upstream="origin/home-ui",
        last_commit_hash="abc",
        last_commit_subject="wip",
        last_commit_time="2026-08-13T00:00:00+08:00",
        last_commit_author="dev",
        is_main_worktree=False,
        feature_guess="home-ui",
    )
    thread = CodexThread(
        id="t1",
        title="home-ui 首页改版",
        cwd="/Users/me/code/seaflow",
        git_branch="home-ui",
        updated_at=1,
        model="gpt",
        archived=False,
        first_user_message="从外服主分支拉一个功能分支叫 home-ui",
        preview="home-ui",
    )
    assert score_thread(thread, snap) >= 6.0


from codex_task_board.board import group_worktrees


def _wt(**kwargs):
    base = dict(
        path="/tmp/x",
        repo="repo",
        repo_root="/tmp/repo",
        branch="feat/home-ui",
        detached=False,
        dirty=False,
        dirty_count=0,
        ahead=0,
        behind=0,
        upstream=None,
        last_commit_hash="abc",
        last_commit_subject="wip",
        last_commit_time="2026-08-13T00:00:00+08:00",
        last_commit_author="dev",
        is_main_worktree=False,
        feature_guess="home-ui",
        inferred_status="active",
    )
    base.update(kwargs)
    return WorktreeSnapshot(**base)


def test_group_worktrees_by_feature():
    groups = group_worktrees(
        [
            _wt(path="/tmp/a", repo="ai-video-api", branch="feat/home-ui"),
            _wt(path="/tmp/b", repo="sea-craft-next", branch="home-ui"),
            _wt(
                path="/tmp/c",
                repo="sea-craft-next-cn",
                branch="credit-membership-ui",
                feature_guess="credit-membership-ui",
                inferred_status="review",
            ),
        ]
    )
    assert len(groups) == 2
    home = next(g for g in groups if g.feature_key == "home-ui")
    assert home.worktree_count == 2
    assert set(home.repos) == {"ai-video-api", "sea-craft-next"}
    assert home.status == "active"
