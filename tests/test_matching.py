import csv
import tempfile
import unittest
from pathlib import Path

from duplicate_listing_finder.matching import (
    compare, group_confidence, group_listings, normalize, prepare, read_listings, write_groups,
)


def listing(id, title='Acme X1 Smartphone', details='', **changes):
    return prepare(dict(id=id, brand='Acme', category='Phones', title=title,
                        details=details, seller=changes.get('seller', 'Seller'),
                        price=changes.get('price', '100')))


class MatchingTests(unittest.TestCase):
    def test_formatting_duplicate(self):
        a = listing('a', 'ACME X1 Smartphone (Black, 8 GB + 128 GB) | 100% Genuine')
        b = listing('b', 'Smartphone X1 - Best Price', '128GB Storage; Black; 8GB RAM',
                    seller='Different', price='999')
        self.assertTrue(compare(a, b).matches)

    def test_conflicts(self):
        for left, right in [('X1', 'X2'), ('X1', 'X1 Pro'),
                            ('X1 8GB 128GB', 'X1 8GB 256GB'),
                            ('X1 Black', 'X1 White'), ('X1 UK 8', 'X1 UK 9'),
                            ('X1 750W', 'X1 500 Watt'), ('X1 new', 'X1 used'),
                            ('X1 Pack of 2', 'X1 Pack of 3')]:
            with self.subTest(left=left, right=right):
                self.assertFalse(compare(listing('a', left), listing('b', right)).matches)

    def test_units_and_condition(self):
        self.assertEqual(normalize('1 L 750 Watt 8 GB'), normalize('1000ml 750W 8gb'))
        self.assertTrue(compare(listing('a', 'X1 Renewed'),
                                listing('b', 'X1 Refurbished Sealed Pack')).matches)
        self.assertFalse(compare(listing('a', 'X1'), listing('b', 'X1 Renewed')).matches)
        self.assertFalse(compare(listing('a', 'X1'), listing('b', 'X1 Pack of 2')).matches)

    def test_singleton(self):
        groups = group_listings([listing('a')])
        self.assertEqual([[r.id for r in g] for g in groups], [['a']])

    def test_missing_spec_is_unknown_and_memory_roles_matter(self):
        a = listing('a', 'X1 Smartphone 5G 8GB RAM 128GB Storage')
        b = listing('b', 'X1 Smartphone 128GB Storage')
        c = listing('c', 'X1 Smartphone 128GB RAM 8GB Storage')
        self.assertTrue(compare(a, b).matches)
        self.assertFalse(compare(a, c).matches)

    def test_indirect_merge_conflict(self):
        a, b, c = listing('a', details='Black'), listing('b'), listing('c', details='White')
        self.assertTrue(compare(a, b).matches)
        self.assertTrue(compare(b, c).matches)
        self.assertFalse(compare(a, c).matches)
        self.assertEqual([[r.id for r in g] for g in group_listings([c, b, a])],
                         [['a', 'b'], ['c']])

    def test_high_confidence_can_share_unknown_attributes(self):
        a, b = listing('a'), listing('b')
        self.assertNotIn('condition', a.attrs)
        self.assertNotIn('pack', a.attrs)
        self.assertTrue(compare(a, b).matches)
        self.assertEqual(group_confidence([a, b]), 'high')

    def test_review_confidence_for_missing_attribute(self):
        a, b, c = listing('a', details='Black'), listing('b', details='Black'), listing('c')
        self.assertEqual(group_confidence([a, b]), 'high')
        self.assertTrue(compare(a, c).matches)
        self.assertEqual(compare(a, c).score, 1.0)
        self.assertEqual(group_confidence([a, b, c]), 'review')

    def test_review_confidence_for_fuzzy_identity(self):
        title = 'X1 wireless portable compact desktop gaming keyboard'
        a, b = listing('a', title), listing('b', title + ' backlit')
        result = compare(a, b)
        self.assertTrue(result.matches)
        self.assertGreaterEqual(result.score, 0.88)
        self.assertLess(result.score, 0.97)
        self.assertEqual(group_confidence([a, b]), 'review')

    def test_output_determinism_and_order(self):
        rows = [listing('c', 'X2'), listing('b'), listing('a')]
        groups = group_listings(rows)
        self.assertEqual(groups, group_listings(list(reversed(rows))))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'groups.csv'
            write_groups(path, rows, groups)
            first = path.read_bytes()
            write_groups(path, rows, group_listings(rows))
            self.assertEqual(first, path.read_bytes())
            with path.open(newline='', encoding='utf-8') as handle:
                output = list(csv.reader(handle))
            self.assertEqual(output, [['id', 'group_id'], ['c', 'G-0002'],
                                      ['b', 'G-0001'], ['a', 'G-0001']])

    def test_csv_validation_and_quoting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input.csv'
            for content, error in [
                ('id,title\na,X1\n', 'Missing required columns'),
                ('id,seller,brand,category,title,details,price\n ,s,b,c,t,,1\n', 'blank ID'),
                ('id,seller,brand,category,title,details,price\na,s,b,c,t,,1\na,s,b,c,t,,2\n',
                 'duplicate ID'),
            ]:
                path.write_text(content, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, error):
                    read_listings(path)
            path.write_text('id,seller,brand,category,title,details,price\n'
                            'a,s,b,c,"Café, X1",,1\n', encoding='utf-8')
            self.assertEqual(read_listings(path)[0].id, 'a')


if __name__ == '__main__':
    unittest.main()
