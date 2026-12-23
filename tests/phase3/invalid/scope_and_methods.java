class ScopeTest {
    public int twice(int n) {
        return n * 2;
    }

    public static void main() {
        int value = 3;
        {
            int hidden = 4;
            int value = 5;
        }
        value = hidden;
        int result = twice();
        int answer = twice("bad");
        int value = 9;
    }
}
