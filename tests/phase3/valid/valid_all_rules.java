class Calculator {
    int base = 10;
    float rate = 1.5;
    int[] values;

    public int add(int a, int b) {
        int result = a + b;
        return result;
    }

    public static void main() {
        int total = 5;
        float widened = total;
        boolean ready = total < 10 && true;
        char letter = 'A';
        String title = "Mini Java";
        int[] data;
        data[0] = 3;
        total = add(total, 2);
        if (ready) {
            int inside = total * 2;
            System.out.println(title);
        } else {
            total = total + 1;
        }
        for (int i = 0; i < 3; i = i + 1) {
            total = total + i;
        }
        while (total > 0) {
            total = total - 1;
        }
    }
}
