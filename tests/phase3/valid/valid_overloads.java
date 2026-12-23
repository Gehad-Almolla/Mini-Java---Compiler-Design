class Overloads {
    public int calculate(int value) {
        return value + 1;
    }

    public float calculate(float value) {
        return value + 1.0;
    }

    public static void main() {
        int first = calculate(2);
        float second = calculate(2.5);
    }
}
