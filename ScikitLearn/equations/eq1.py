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
    # Indented so all 100 rows get calculated and appended
    op = (10 * a) + (2 * b) + (3 * c)
    TRAIN_INPUT.append([a, b, c])
    TRAIN_OUTPUT.append(op)

# Create and train the linear regression model
predictor = LinearRegression(n_jobs=-1)
predictor.fit(X=TRAIN_INPUT, y=TRAIN_OUTPUT)

# Test the model (expected output: 10*10 + 2*20 + 3*30 = 230)
X_TEST = [[10, 20, 30]]
outcome = predictor.predict(X=X_TEST)
coefficients = predictor.coef_

print('Outcome: {} \nCoefficients: {}'.format(outcome, coefficients))
