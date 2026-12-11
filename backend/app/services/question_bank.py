MATH_QUESTIONS = [
    # fractions
    {"topic": "fractions", "question": "Simplify 4/8", "choices": ["1/2", "2/4", "4/8", "1/4"], "answer": "1/2", "difficulty": 0.3, "explanation": "Divide numerator and denominator by their GCD, 4: 4/8 = 1/2."},
    {"topic": "fractions", "question": "Add 1/3 + 1/6", "choices": ["1/2", "2/9", "1/3", "3/6"], "answer": "1/2", "difficulty": 0.4, "explanation": "Use a common denominator of 6: 2/6 + 1/6 = 3/6 = 1/2."},
    {"topic": "fractions", "question": "What is 3/5 as a decimal?", "choices": ["0.3", "0.5", "0.6", "0.75"], "answer": "0.6", "difficulty": 0.3, "explanation": "Divide 3 by 5: 3/5 = 0.6."},
    {"topic": "fractions", "question": "Which is larger: 7/8 or 5/6?", "choices": ["7/8", "5/6", "They are equal", "Cannot tell"], "answer": "7/8", "difficulty": 0.65, "explanation": "With denominator 24: 7/8 = 21/24 and 5/6 = 20/24, so 7/8 is larger."},
    # algebra
    {"topic": "algebra", "question": "Solve for x: 2x + 4 = 10", "choices": ["x=3", "x=2", "x=7", "x=5"], "answer": "x=3", "difficulty": 0.5, "explanation": "Subtract 4 from both sides (2x = 6), then divide by 2: x = 3."},
    {"topic": "algebra", "question": "Solve for x: 5x - 7 = 18", "choices": ["x=3", "x=4", "x=5", "x=6"], "answer": "x=5", "difficulty": 0.5, "explanation": "Add 7 to both sides (5x = 25), then divide by 5: x = 5."},
    {"topic": "algebra", "question": "If y = 3x + 2 and x = 4, what is y?", "choices": ["10", "12", "14", "16"], "answer": "14", "difficulty": 0.4, "explanation": "Substitute x = 4: y = 3*4 + 2 = 14."},
    {"topic": "algebra", "question": "Solve for x: 3(x - 2) = 15", "choices": ["x=5", "x=7", "x=3", "x=9"], "answer": "x=7", "difficulty": 0.8, "explanation": "Divide by 3: x - 2 = 5, then add 2: x = 7."},
    # geometry
    {"topic": "geometry", "question": "Area of rectangle 3x4", "choices": ["12", "7", "14", "10"], "answer": "12", "difficulty": 0.3, "explanation": "Area = length * width = 3 * 4 = 12."},
    {"topic": "geometry", "question": "A triangle has angles 48° and 92°. What is the third angle?", "choices": ["30°", "40°", "50°", "60°"], "answer": "40°", "difficulty": 0.4, "explanation": "Angles sum to 180°: 180 - 48 - 92 = 40°."},
    {"topic": "geometry", "question": "Perimeter of a square with side 6", "choices": ["12", "18", "24", "36"], "answer": "24", "difficulty": 0.3, "explanation": "Perimeter = 4 * 6 = 24."},
    {"topic": "geometry", "question": "Area of a circle with radius 3 (use pi = 3.14)", "choices": ["28.26", "18.84", "9.42", "56.52"], "answer": "28.26", "difficulty": 0.8, "explanation": "Area = pi * r^2 = 3.14 * 9 = 28.26."},
    # ratios
    {"topic": "ratios", "question": "A recipe uses 3 cups flour for 2 cups sugar. For 9 cups flour, how much sugar?", "choices": ["4", "5", "6", "7"], "answer": "6", "difficulty": 0.5, "explanation": "Flour tripled (3 to 9), so sugar also triples: 2 * 3 = 6 cups."},
    {"topic": "ratios", "question": "Simplify the ratio 12:18", "choices": ["2:3", "3:2", "6:9", "4:5"], "answer": "2:3", "difficulty": 0.4, "explanation": "Divide both terms by their GCD, 6: 12:18 = 2:3."},
    {"topic": "ratios", "question": "A map scale is 1 cm : 5 km. How many km is 7 cm on the map?", "choices": ["12 km", "35 km", "7 km", "70 km"], "answer": "35 km", "difficulty": 0.65, "explanation": "7 cm * 5 km per cm = 35 km."},
    {"topic": "ratios", "question": "Divide 30 in the ratio 2:3. What is the larger part?", "choices": ["12", "15", "18", "20"], "answer": "18", "difficulty": 0.85, "explanation": "Total parts = 5, each part = 6. The larger part (3 parts) = 18."},
    # percentages
    {"topic": "percentages", "question": "What is 25% of 80?", "choices": ["15", "20", "25", "30"], "answer": "20", "difficulty": 0.3, "explanation": "25% = 0.25, and 0.25 * 80 = 20."},
    {"topic": "percentages", "question": "What is 15% of 200?", "choices": ["15", "30", "45", "20"], "answer": "30", "difficulty": 0.5, "explanation": "15% = 0.15, and 0.15 * 200 = 30."},
    {"topic": "percentages", "question": "A $50 item is discounted by 20%. What is the sale price?", "choices": ["$35", "$40", "$45", "$30"], "answer": "$40", "difficulty": 0.65, "explanation": "20% of $50 is $10, so the sale price is $50 - $10 = $40."},
    {"topic": "percentages", "question": "From 40 to 50 is what percent increase?", "choices": ["10%", "20%", "25%", "5%"], "answer": "25%", "difficulty": 0.85, "explanation": "Increase is 10; 10/40 = 0.25 = 25%."},
    # graphs
    {"topic": "graphs", "question": "Which point is on y = 2x + 1 when x = 3?", "choices": ["(3, 5)", "(3, 6)", "(3, 7)", "(3, 8)"], "answer": "(3, 7)", "difficulty": 0.5, "explanation": "Substitute x = 3: y = 2*3 + 1 = 7, giving (3, 7)."},
    {"topic": "graphs", "question": "What is the y-intercept of y = 3x - 4?", "choices": ["3", "-4", "4", "0"], "answer": "-4", "difficulty": 0.55, "explanation": "In y = mx + c, c is the y-intercept; here c = -4."},
    {"topic": "graphs", "question": "What is the gradient of y = 5x + 2?", "choices": ["2", "5", "7", "-5"], "answer": "5", "difficulty": 0.6, "explanation": "In y = mx + c, m is the gradient; here m = 5."},
    {"topic": "graphs", "question": "For y = -x + 4, what is x when y = 1?", "choices": ["x=3", "x=5", "x=-3", "x=4"], "answer": "x=3", "difficulty": 0.85, "explanation": "1 = -x + 4, so x = 3."},
]
