
# Importing required libraries
import numpy as np
import pandas as pd

# Loading dataset
dataset = pd.read_csv("railway_gauges 1.csv")

# Display first 5 rows
print(dataset.head())

# Cleaning column names
dataset.columns = dataset.columns.str.strip()

# Converting Year into numeric format
dataset['Year'] = dataset['Year'].astype(str).str[:4]
dataset['Year'] = pd.to_numeric(dataset['Year'], errors='coerce')

# Converting other columns into numeric format
features = ['Broad Gauge', 'Metre Gauge', 'Narrow Gauge', 'Total']

for col in features:
    dataset[col] = pd.to_numeric(dataset[col], errors='coerce')

# Handling missing values
dataset = dataset.dropna()

# Creating classification target
dataset['Category'] = pd.qcut(
    dataset['Total'],
    q=3,
    labels=['Low', 'Medium', 'High']
)

# Selecting features (X) and target (y)
X = dataset[
    ['Year', 'Broad Gauge', 'Metre Gauge', 'Narrow Gauge']
].values

y = dataset['Category'].astype(str).values

# Display shape of data
print('-' * 80)
print("Shape of X:", X.shape)
print("Shape of y:", y.shape)

# Splitting dataset into training and testing sets
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=0,
    stratify=y
)

print('-' * 80)
print("Length of X_train:", len(X_train))
print("Length of X_test:", len(X_test))
print("Length of y_train:", len(y_train))
print("Length of y_test:", len(y_test))

# Feature Scaling and Missing Value Handling
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from sklearn.metrics import accuracy_score

# ============================================================
# 1. Support Vector Machine (SVM)
# ============================================================

from sklearn.svm import SVC

classifier = make_pipeline(
    SimpleImputer(strategy='median'),
    StandardScaler(),
    SVC()
)

print("\n1. Support Vector Machine (SVM)")
classifier.fit(X_train, y_train)
y_pred = classifier.predict(X_test)

print("Accuracy Score: {:.2%}".format(
    accuracy_score(y_test, y_pred)
))


# ============================================================
# 2. Logistic Regression
# ============================================================

from sklearn.linear_model import LogisticRegression

classifier = make_pipeline(
    SimpleImputer(strategy='median'),
    StandardScaler(),
    LogisticRegression(max_iter=2000)
)

print("\n2. Logistic Regression")
classifier.fit(X_train, y_train)
y_pred = classifier.predict(X_test)

print("Accuracy Score: {:.2%}".format(
    accuracy_score(y_test, y_pred)
))


# ============================================================
# 3. Naive Bayes
# ============================================================

from sklearn.naive_bayes import GaussianNB

classifier = make_pipeline(
    SimpleImputer(strategy='median'),
    StandardScaler(),
    GaussianNB()
)

print("\n3. Naive Bayes")
classifier.fit(X_train, y_train)
y_pred = classifier.predict(X_test)

print("Accuracy Score: {:.2%}".format(
    accuracy_score(y_test, y_pred)
))


# ============================================================
# 4. Decision Tree Classifier
# ============================================================

from sklearn.tree import DecisionTreeClassifier

classifier = make_pipeline(
    SimpleImputer(strategy='median'),
    DecisionTreeClassifier(random_state=0)
)

print("\n4. Decision Tree Classifier")
classifier.fit(X_train, y_train)
y_pred = classifier.predict(X_test)

print("Accuracy Score: {:.2%}".format(
    accuracy_score(y_test, y_pred)
))


# ============================================================
# 5. Random Forest Classifier
# ============================================================

from sklearn.ensemble import RandomForestClassifier

classifier = make_pipeline(
    SimpleImputer(strategy='median'),
    RandomForestClassifier(
        n_estimators=100,
        random_state=0
    )
)

print("\n5. Random Forest Classifier")
classifier.fit(X_train, y_train)
y_pred = classifier.predict(X_test)

print("Accuracy Score: {:.2%}".format(
    accuracy_score(y_test, y_pred)
))


# ============================================================
# 6. K-Nearest Neighbors (KNN)
# ============================================================

from sklearn.neighbors import KNeighborsClassifier

classifier = make_pipeline(
    SimpleImputer(strategy='median'),
    StandardScaler(),
    KNeighborsClassifier(n_neighbors=5)
)

print("\n6. K-Nearest Neighbors (KNN)")
classifier.fit(X_train, y_train)
y_pred = classifier.predict(X_test)

print("Accuracy Score: {:.2%}".format(
    accuracy_score(y_test, y_pred)
))


# ============================================================
# 7. Gradient Boosting Classifier
# ============================================================

from sklearn.ensemble import GradientBoostingClassifier

classifier = make_pipeline(
    SimpleImputer(strategy='median'),
    GradientBoostingClassifier(random_state=0)
)

print("\n7. Gradient Boosting Classifier")
classifier.fit(X_train, y_train)
y_pred = classifier.predict(X_test)

print("Accuracy Score: {:.2%}".format(
    accuracy_score(y_test, y_pred)
))


# ============================================================
# 8. Multi-Layer Perceptron (Neural Network)
# ============================================================

from sklearn.neural_network import MLPClassifier

classifier = make_pipeline(
    SimpleImputer(strategy='median'),
    StandardScaler(),
    MLPClassifier(
        hidden_layer_sizes=(50,),
        max_iter=3000,
        random_state=0
    )
)

print("\n8. Multi-Layer Perceptron (Neural Network)")
classifier.fit(X_train, y_train)
y_pred = classifier.predict(X_test)

print("Accuracy Score: {:.2%}".format(
    accuracy_score(y_test, y_pred)
))


# Final Output
print("\n" + "=" * 60)
print("ALL 8 CLASSIFICATION ALGORITHMS COMPLETED")
print("=" * 60)
