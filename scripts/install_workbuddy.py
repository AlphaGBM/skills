"""Install one complete package; never overwrite an existing host Skill."""
import argparse
import json
from pathlib import Path
import shutil


def install(skill, skills_dir):
    root = Path(__file__).resolve().parents[1]
    ids = {item['id'] for item in json.loads((root / 'catalog/product.json').read_text())['skills']}
    if skill not in ids:
        raise ValueError('Unknown Skill')
    source = root / 'skills' / skill
    if not (source / 'SKILL.md').is_file() or not (source / 'scripts/run.py').is_file():
        raise ValueError('Incomplete source package')
    destination = Path(skills_dir).expanduser() / skill
    # copytree creates the destination exclusively, including rejecting dangling symlinks.
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill', required=True)
    parser.add_argument('--skills-dir', default=str(Path.home() / '.codebuddy/skills'))
    args = parser.parse_args()
    try:
        destination = install(args.skill, args.skills_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, 'Installation stopped: ' + str(error) + '\n')
    print('Installed: ' + str(destination))
    print('Verify discovery in WorkBuddy. File copy alone does not prove native activation.')


if __name__ == '__main__':
    main()
