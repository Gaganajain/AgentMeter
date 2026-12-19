from report import summarise

HEADER = "date,product,quantity,price\n"


def test_simple_report():
    result = summarise(HEADER + "2026-01-01,Tea,2,50\n2026-01-02,Milk,1,30")
    assert result["products"] == [("Tea", 2, 100.0), ("Milk", 1, 30.0)]
    assert result["total"] == 130
    assert result["skipped"] == 0


def test_empty_lines():
    result = summarise(HEADER + "\n2026-01-01,Tea,2,50\n   \n\n")
    assert result["products"] == [("Tea", 2, 100.0)]
    assert result["skipped"] == 0


def test_quoted_product():
    result = summarise(HEADER + '2026-01-01,"Pens, blue",2,15\n')
    assert result["products"] == [("Pens, blue", 2, 30.0)]


def test_same_product_in_other_spelling():
    result = summarise(HEADER + "d, Tea ,2,50\nd,tea,1,50\nd, TEA,2,50\n")
    assert result["products"] == [("Tea", 5, 250.0)]


def test_bad_lines_are_counted():
    result = summarise(HEADER + "d,Tea,2,50\nd,Tea,two,50\nd,Tea,1.5,50\n"
                                "d,Tea,2,cheap\nd,Tea,2\nd,Tea,2,50,extra\n")
    assert result["products"] == [("Tea", 2, 100.0)]
    assert result["skipped"] == 5


def test_refunds_lower_the_totals():
    result = summarise(HEADER + "d,Tea,5,50\nd,Tea,-2,50\nd,Milk,1,30\n")
    assert result["products"] == [("Tea", 3, 150.0), ("Milk", 1, 30.0)]
    assert result["total"] == 180


def test_sorting():
    result = summarise(HEADER + "d,Milk,1,30\nd,Bread,1,30\nd,Tea,1,90\nd,Salt,1,5\n")
    assert [row[0] for row in result["products"]] == ["Tea", "Bread", "Milk", "Salt"]


def test_money_is_rounded():
    result = summarise(HEADER + "d,Gum,3,0.1\nd,Gum,3,0.1\n")
    assert result["products"] == [("Gum", 6, 0.6)]
    assert result["total"] == 0.6


def test_only_a_header():
    expected = {"products": [], "total": 0, "skipped": 0}
    assert summarise(HEADER) == expected
    assert summarise(HEADER.strip()) == expected


def test_everything_together():
    text = HEADER + '\n2026-01-01,tea,2,50\nbad line\n2026-01-02,"Pens, blue",2,15\n' \
                    "2026-01-03,TEA,3,50\n"
    assert summarise(text) == {
        "products": [("tea", 5, 250.0), ("Pens, blue", 2, 30.0)],
        "total": 280.0, "skipped": 1}
