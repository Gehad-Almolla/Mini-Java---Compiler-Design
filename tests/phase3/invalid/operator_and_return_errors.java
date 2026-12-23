class OperatorChecks {
    public void badVoidReturn() {
        return 1;
    }

    public int loopOnlyReturn(boolean condition) {
        while (condition) {
            return 1;
        }
    }

    public static void main() {
        boolean logical = 1 && false;
        int arithmetic = 1 + true;
        boolean equality = 1 == "one";
        int value = 2;
        if ("not boolean") {
            value = 3;
        }
        int cascade = missingValue + 1;
    }
}
