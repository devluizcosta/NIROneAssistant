import matplotlib.pyplot as plt


def plot_reference(df):

    plt.figure(figsize=(10,5))

    plt.plot(df["Reference"], marker="o")

    plt.grid(True)

    plt.xlabel("Sample")

    plt.ylabel("Reference Moisture (%)")

    plt.title("Reference Moisture")

    plt.show()