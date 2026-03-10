import db_manager

def seed_dummy_questions():
    dummy_questions = [
        # Python
        ('Python', 'What is the output of print(2**3)?', '6', '8', '9', '12', 'b'),
        ('Python', 'Which keyword is used for function definition in Python?', 'function', 'method', 'def', 'func', 'c'),
        ('Python', 'What is the correct file extension for Python files?', '.pyt', '.py', '.pw', '.python', 'b'),
        ('Python', 'Which of these is a mutable data type in Python?', 'tuple', 'string', 'list', 'int', 'c'),
        ('Python', 'How do you start a comment in Python?', '//', '/*', '#', '--', 'c'),
        ('Python', 'What is the output of print(10//3)?', '3.33', '3', '4', 'Error', 'b'),
        ('Python', 'Which keyword is used to define a function in Python?', 'func', 'define', 'def', 'function', 'c'),
        ('Python', 'Which data type is immutable?', 'List', 'Dictionary', 'Set', 'Tuple', 'd'),
        ('Python', 'What does len() function do?', 'Counts characters', 'Counts items', 'Counts numbers', 'Counts lines', 'b'),
        ('Python', 'Which symbol is used for comments in Python?', '//', '/* */', '#', '--', 'c'),

        
        # Java
        ('Java', 'Which data type is used to store text in Java?', 'String', 'str', 'Text', 'txt', 'a'),
        ('Java', 'What is the entry point of a Java program?', 'start()', 'main()', 'init()', 'run()', 'b'),
        ('Java', 'Which keyword is used to create an object in Java?', 'create', 'new', 'make', 'build', 'b'),
        ('Java', 'Which of these is NOT a primitive data type in Java?', 'int', 'double', 'String', 'boolean', 'c'),
        ('Java', 'What is the default value of a boolean variable in Java?', 'true', 'false', 'null', '0', 'b'),
        ('Java', 'Which keyword is used to create an object?', 'new', 'class', 'object', 'create', 'a'),
        ('Java', 'Which method is the entry point of Java program?', 'start()', 'run()', 'main()', 'init()', 'c'),
        ('Java', 'Which data type is used for true/false values?', 'int', 'char', 'boolean', 'String', 'c'),
        ('Java', 'Which operator is used for inheritance?', 'extends', 'implements', 'inherits', 'instanceof', 'a'),
        ('Java', 'Java is a ______ language.', 'Low-level', 'Machine-level', 'High-level', 'Assembly', 'c'),

        
        # Mathematics
        ('Mathematics', 'What is the square root of 144?', '10', '11', '12', '14', 'c'),
        ('Mathematics', 'What is 7 * 8?', '54', '56', '58', '62', 'b'),
        ('Mathematics', 'What is the value of Pi (approx)?', '3.12', '3.14', '3.16', '3.18', 'b'),
        ('Mathematics', 'What is 15% of 200?', '20', '25', '30', '35', 'c'),
        ('Mathematics', 'Solve for x: 2x + 5 = 15', '3', '5', '7', '10', 'b'),
        ('Mathematics', 'What is 15 × 4?', '60', '45', '50', '55', 'a'),
        ('Mathematics', 'What is the value of π (approx)?', '3.14', '2.14', '1.14', '4.14', 'a'),
        ('Mathematics', 'What is 25% of 200?', '25', '50', '75', '100', 'b'),
        ('Mathematics', 'What is 7²?', '14', '21', '49', '28', 'c'),
        ('Mathematics', 'What is the smallest prime number?', '0', '1', '2', '3', 'c'),

        
        # Science
        ('Science', 'What is the chemical symbol for water?', 'HO', 'H2O', 'O2', 'H2', 'b'),
        ('Science', 'Which planet is known as the Red Planet?', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'b'),
        ('Science', 'What is the hardest natural substance on Earth?', 'Gold', 'Iron', 'Diamond', 'Platinum', 'c'),
        ('Science', 'Which gas do plants absorb from the atmosphere?', 'Oxygen', 'Nitrogen', 'Carbon Dioxide', 'Hydrogen', 'c'),
        ('Science', 'What is the powerhouse of the cell?', 'Nucleus', 'Ribosome', 'Mitochondria', 'Chloroplast', 'c'),
        ('Science', 'Which gas is essential for breathing?', 'Carbon Dioxide', 'Oxygen', 'Nitrogen', 'Hydrogen', 'b'),
        ('Science', 'Water freezes at what temperature (°C)?', '0', '50', '100', '-10', 'a'),
        ('Science', 'Which organ pumps blood in human body?', 'Lungs', 'Brain', 'Heart', 'Liver', 'c'),
        ('Science', 'Which vitamin is obtained from sunlight?', 'Vitamin A', 'Vitamin B', 'Vitamin C', 'Vitamin D', 'd'),
        ('Science', 'Plants prepare food by which process?', 'Respiration', 'Photosynthesis', 'Digestion', 'Transpiration', 'b'),

        
        # General
        ('General', 'What is the capital of France?', 'Berlin', 'Madrid', 'Paris', 'Rome', 'c'),
        ('General', 'Which is the largest ocean on Earth?', 'Atlantic', 'Indian', 'Arctic', 'Pacific', 'd'),
        ('General', 'Who wrote "Romeo and Juliet"?', 'Charles Dickens', 'William Shakespeare', 'Mark Twain', 'Jane Austen', 'b'),
        ('General', 'Which country is known as the Land of the Rising Sun?', 'China', 'Japan', 'Korea', 'Thailand', 'b'),
        ('General', 'How many continents are there on Earth?', '5', '6', '7', '8', 'c'),
        ('General', 'Which is the national animal of India?', 'Lion', 'Tiger', 'Elephant', 'Leopard', 'b'),
        ('General', 'How many days are there in a leap year?', '365', '366', '364', '360', 'b'),
        ('General', 'Which festival is known as the festival of lights?', 'Holi', 'Diwali', 'Eid', 'Christmas', 'b'),
        ('General', 'Which is the largest ocean?', 'Atlantic', 'Indian', 'Arctic', 'Pacific', 'd'),
        ('General', 'Who is known as the Father of the Nation (India)?', 'Jawaharlal Nehru', 'Subhash Bose', 'Mahatma Gandhi', 'Bhagat Singh', 'c')

    ]

    for q in dummy_questions:
        try:
            db_manager.add_question(q[1], q[2], q[3], q[4], q[5], q[6], q[0])
        except Exception as e:
            print(f"Error inserting question: {e}")

    print("seeded successfully!")

if __name__ == "__main__":
    seed_dummy_questions()
