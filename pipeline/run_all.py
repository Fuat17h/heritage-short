# Single entry-point orchestrator

import argparse
from pipeline.assemble_stage import run_final_exports, run_radio_cut
from pipeline.common import load_and_validate_storyboard
from pipeline.keyframes_stage import run_keyframes
from pipeline.music_stage import run_music
from pipeline.narration_stage import run_narration
from pipeline.shots_stage import run_shots


def main() -> None:
    parser = argparse.ArgumentParser(description="Heritage Short Pipeline")
    parser.add_argument("--radio-only", action="store_true", help="Run narration + radio cut only")
    args = parser.parse_args()

    load_and_validate_storyboard()
    run_narration()
    score_path = run_music()

    if args.radio_only:
        run_radio_cut(score_path)
        return

    run_keyframes()
    run_shots()
    run_final_exports(score_path)


if __name__ == "__main__":
    main()