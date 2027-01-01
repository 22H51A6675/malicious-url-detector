from API import get_prediction, load_model, validate

examples = [("https://www.google.com", 0.733), ("https://www.amazon.in", 0.746),
            ("http://192.0.2.10/login/verify-account?id=123456", 100.000)]

if __name__ == "__main__":
    for url, expected in examples:
        score = get_prediction(url)
        print(validate(url), f"{score:.3f}%")
        assert abs(score - expected) < 0.02, "Score differs from baseline"
    assert load_model.cache_info().hits == 2
    print("Three reference scores matched. Model cache verified.")
