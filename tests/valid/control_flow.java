class TestControl {
    public static void main() {
        if (x > 0) {
            y = 1;
        } else {
            y = 2;
        }

        if (a < b)
            if (b < c)
                x = 1;
            else
                x = 2;

        while (i < 10) {
            i = i + 1;
        }

        for (int i = 0; i < 5; i = i + 1) {
            sum = sum + i;
        }

        for (;;) {
            x = 1;
        }
    }
}