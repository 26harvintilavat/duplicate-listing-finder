import argparse
import csv
from collections import Counter
from pathlib import Path

from .matching import group_confidence, group_listings, read_listings, write_groups


def main() -> None:
    parser = argparse.ArgumentParser(description='Conservative duplicate listing finder')
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError('Input and output must be different files')
        rows = read_listings(args.input)
        groups = group_listings(rows)
        write_groups(args.output, rows, groups)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f'Error: {exc}\n')
    duplicates = [g for g in groups if len(g) > 1]
    confidence = Counter(group_confidence(g) for g in duplicates)
    print(f'Input listings: {len(rows)}')
    print(f'Distinct product groups: {len(groups)}')
    print(f'Groups with multiple listings: {len(duplicates)}')
    print(f'Singletons: {len(groups) - len(duplicates)}')
    print(f'Duplicate group confidence: high={confidence["high"]}, review={confidence["review"]}')
    print('Confidence describes weakest-pair text agreement and extracted attribute coverage;')
    print('it is a heuristic, not measured accuracy or a probability of correctness.')


if __name__ == '__main__':
    main()
