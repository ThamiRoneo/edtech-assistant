# Topics seeded by the knowledge seed endpoint (names match chunk metadata
# "topic" values and question-bank topics, lower-cased in the bank).
TOPIC_SEED = [
    {"name": "fractions", "grade_level": "K-12"},
    {"name": "ratios", "grade_level": "K-12"},
    {"name": "percentages", "grade_level": "K-12"},
    {"name": "algebra", "grade_level": "K-12"},
    {"name": "geometry", "grade_level": "K-12"},
    {"name": "graphs", "grade_level": "K-12"},
]

# Direct prerequisite edges: topic -> topics that must be mastered first.
# Conservative and defensible for the seeded question bank:
# - ratios need fraction simplification (GCD) to reduce/compare ratios.
# - percentages are ratios per hundred and rely on fraction/decimal conversion.
# - algebra equations here manipulate fractions.
# - linear graphs (y = mx + c) need linear equations.
# fractions and geometry are entry points (no prerequisites).
PREREQUISITE_EDGES: dict[str, list[str]] = {
    "fractions": [],
    "geometry": [],
    "ratios": ["fractions"],
    "percentages": ["fractions", "ratios"],
    "algebra": ["fractions"],
    "graphs": ["algebra"],
}

CURRICULUM_SEED = [
    {"source": "k12_fractions.md", "content": "Fractions: numerator/denominator, simplify by GCD. To add fractions with different denominators, find a common denominator first, then add the numerators.", "metadata": {"grade": "K-12", "topic": "fractions"}},
    {"source": "k12_fractions.md", "content": "Fractions as decimals: divide the numerator by the denominator. 3/5 = 0.6. Compare fractions by converting to a common denominator or to decimals.", "metadata": {"grade": "K-12", "topic": "fractions"}},
    {"source": "k12_algebra.md", "content": "Linear equations: isolate variable, balance both sides. To solve 2x + 4 = 10, subtract 4 from both sides (2x = 6), then divide by 2 (x = 3).", "metadata": {"grade": "K-12", "topic": "algebra"}},
    {"source": "k12_algebra.md", "content": "Evaluating expressions: substitute the given value and follow substitution. If y = 3x + 2 and x = 4, then y = 3*4 + 2 = 14.", "metadata": {"grade": "K-12", "topic": "algebra"}},
    {"source": "k12_geometry.md", "content": "Area of a rectangle is length * width (3 by 4 gives 12). Perimeter is 2*(length + width), so a square with side 6 has perimeter 24.", "metadata": {"grade": "K-12", "topic": "geometry"}},
    {"source": "k12_geometry.md", "content": "Angles in a triangle sum to 180 degrees. If two angles are 48 and 92 degrees, the third is 180 - 48 - 92 = 40 degrees.", "metadata": {"grade": "K-12", "topic": "geometry"}},
    {"source": "k12_ratios.md", "content": "Ratios are proportional: multiply every term by the same factor. A recipe with 3 cups flour for 2 cups sugar needs 9 cups flour (x3) for 6 cups sugar.", "metadata": {"grade": "K-12", "topic": "ratios"}},
    {"source": "k12_percentages.md", "content": "Percent of a quantity: convert the percent to a decimal and multiply. 25% of 80 is 0.25 * 80 = 20.", "metadata": {"grade": "K-12", "topic": "percentages"}},
    {"source": "k12_graphs.md", "content": "Linear graphs y = mx + c: substitute x to find y. For y = 2x + 1 at x = 3, y = 2*3 + 1 = 7, so the point is (3, 7).", "metadata": {"grade": "K-12", "topic": "graphs"}},
]
