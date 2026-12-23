class First {
    int count = 0;
    public int convert(float x) {
        if (x > 0.0) {
            return 1;
        } else {
            return 0;
        }
    }
    public static void main() {
        int count = 2;
        float amount = count;
        int result = convert(amount);
        {
            int inner = result;
            inner = inner + 1;
        }
        count = count + 1;
    }
}
