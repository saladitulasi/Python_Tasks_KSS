# Import the libraries
from random import randint
from sklearn.linear_model import LinearRegression

# Create a range limit for random numbers and a count of rows in the training set
TRAIN_SET_LIMIT = 1000
TRAIN_SET_COUNT = 100

# Create empty lists for input 'X' and output 'Y'
TRAIN_INPUT = list()
TRAIN_OUTPUT = list()

# Create and append a randomly generated data set to the input and output
for i in range(TRAIN_SET_COUNT):
    a = randint(0, TRAIN_SET_LIMIT)
    b = randint(0, TRAIN_SET_LIMIT)
    c = randint(0, TRAIN_SET_LIMIT)
    d = randint(0, TRAIN_SET_LIMIT)
    
    # Linear function: 7a + 3b + 4c + 9d
    op = (7 * a) + (3 * b) + (4 * c) + (9 * d)
    TRAIN_INPUT.append([a, b, c, d])
    TRAIN_OUTPUT.append(op)

# Create and train the linear regression model
predictor = LinearRegression(n_jobs=-1)
predictor.fit(X=TRAIN_INPUT, y=TRAIN_OUTPUT)

# Test the model with 4 inputs (expected output: 7*10 + 3*20 + 4*30 + 9*40 = 610)
X_TEST = [[10, 20, 30, 40]]
outcome = predictor.predict(X=X_TEST)
coefficients = predictor.coef_

print('Outcome: {} \nCoefficients: {}'.format(outcome, coefficients))
