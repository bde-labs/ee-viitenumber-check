import os
import sys


USAGE = "usage: ee-viitenumber-check <file>\n"
HELP = ("ee-viitenumber-check <file>\n"
        "Check one saved Estonian reference number.\n"
        "The last digit is the 7-3-1 check digit.\n")


def classify(data: bytes) -> str:
    if len(data) > 64:
        return "too-large"
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(byte < 48 or byte > 57 for byte in data):
        return "bad-char"
    if not 2 <= len(data) <= 20:
        return "bad-length"
    total = sum((byte - 48) * (7, 3, 1)[index % 3]
                for index, byte in enumerate(reversed(data[:-1])))
    if data[-1] - 48 != (10 - total % 10) % 10:
        return "bad-check"
    return ""


def main() -> int:
    args = sys.argv[1:]
    if len(args) != 1:
        sys.stderr.write(USAGE)
        return 2
    path = args[0]
    if path in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if path != "-" and path.startswith("-"):
        sys.stderr.write(USAGE)
        return 2
    try:
        if path == "-":
            data = os.read(0, 65)
        else:
            if os.lstat(path).st_mode & 0o170000 != 0o100000:
                raise OSError("not a regular file")
            fd = os.open(path, os.O_RDONLY)
            try:
                data = os.read(fd, 65)
            finally:
                os.close(fd)
    except OSError:
        print("error unreadable")
        return 1
    error = classify(data)
    if error:
        print("error " + error)
        return 1
    print("ee-viitenumber-check " + data.removesuffix(b"\n").decode("ascii"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
