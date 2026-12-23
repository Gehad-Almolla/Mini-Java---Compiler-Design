class ForwardCalls {
    public static void main(String[] args) {
        int answer = later(3);
    }

    public int later(int value) {
        return value + 1;
    }
}
