import sys


def main():
    print(
        "This is a workspace! Run the desired package using `uv run --package <PACKAGE>`!",
        file=sys.stderr,
    )
    exit(1)


if __name__ == "__main__":
    main()
