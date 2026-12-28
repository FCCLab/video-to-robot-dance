"""Markdown table, one row per beat: what the dancer does, and hips / height / lean / chest turn of the dancer, v8 and v9.
python beats_table.py v8name v9name"""

from score import B_, D, K, O, OUT, Ro, T, chest_yaw, gaussian_filter1d, np, sys, walk
from bodykeys import height as DANCER_HEIGHT

DOES = {
    0: "Đứng chờ, tay xuôi",
    1: "Hai tay sắp lên theo đường giữa người, lòng tay sát nhau",
    2: "Đẩy hai lòng tay sang hai bên; chân phải vừa đặt sang phải; người chìm ngay sau phách",
    3: "Hai cổ tay chéo như cánh bướm trước mặt; chân phải đã thu về",
    4: "Đẩy hai bên lần hai; chân trái đặt sang trái",
    5: "Chéo cổ tay lần hai; chân trái thu về",
    6: "Tay trái đã chống hông; tay phải chỉ sang bên trái, ngực quay trái",
    7: "Tay phải thẳng quét ngang trước mặt sang phải",
    8: "Tay phải đã sang tới bên phải, cổ tay hất nhẹ",
    9: "Tay trái rời hông; người chìm lấy đà",
    10: "Dải lụa bên trái, ngang mặt; chân trái chấm 1",
    11: "Hai bàn tay cụp; chân trái chấm 2; rồi bung và đẩy sang trái",
    12: "Cụp lần nữa, thấp hơn một nấc; chân trái chấm 3",
    13: "Cụp, chân trái chấm 4; hai tay sắp bay qua đầu sang phải",
    14: "Dải lụa bên phải, cao; chân phải chấm 1; cụp rồi bung",
    15: "Cụp, xuống một nấc; chân phải chấm 2",
    16: "Cụp, xuống nữa; chân phải chấm 3; người nghiêng trái nhiều nhất khúc này",
    17: "Hai tay rủ thấp; chân phải chấm 4; người chìm lấy đà",
    18: "TUNG: chân phải bước tới, hai tay bung chữ V",
    19: "Giữ chữ V như nâng hai khay; chân trái bước tới",
    20: "Lùi chân phải; hai tay xuống sát người",
    21: "Lùi chân trái",
    22: "TUNG lần hai: chân phải bước tới",
    23: "Giữ chữ V; chân trái bước tới",
    24: "Lùi chân phải",
    25: "Lùi chân trái",
    26: "Chân phải đặt mũi ra trước; người chìm; cổ tay sắp chéo thấp",
    27: "Hai tay vừa mở ra từ trên đầu: bắt đầu vòng tròn",
    28: "Vòng tròn rộng nhất, lòng tay đẩy ra ngoài",
    29: "Vòng tròn khép ở dưới; người chìm",
    30: "Hoa sen: hai cổ tay chéo trước mặt; người cao",
    31: "Cằm tựa lên hai mu bàn tay; người chìm",
    32: "Cổ tay dẫn lên và ra ngoài, bàn tay sắp nở",
    33: "Hai tay hạ xuống",
    34: "Hai tay múc lên rồi úp qua; sắp ấn sang phải",
    35: "Ấn sóng bên phải lần hai",
    36: "Đổi bên: ấn sóng bên trái",
    37: "Ấn sóng bên trái lần hai",
    38: "Với xa sang phải rồi GIỮ (18,4–18,75)",
    39: "Hết giữ; tay sắp múc lên, lòng tay ngửa",
    40: "Ôm: hai tay chéo trước ngực, mặt nhìn sang trái",
    41: "Hai tay về hai bên eo; người chìm",
    42: "Vẫy 1: lòng tay bung ra khán giả; nghiêng trái",
    43: "Vẫy 2; nghiêng trái",
    44: "Vẫy 3; nghiêng phải",
    45: "Vẫy 4; nghiêng phải",
    46: "Vẫy 5; nghiêng trái rồi GIỮ",
    47: "Giữ yên",
    48: "Hai tay bắt đầu đổ xuống bên phải",
    49: "Quét tới hông phải; người chìm sâu, mắt nhìn xuống",
    64: "Hai tay bắt đầu đổ xuống bên phải",
    65: "Cúi chào về bên phải: chìm sâu nhất bài",
    66: "Đứng lên, hai tay buông",
    67: "Tay trái thả ra ngoài, thấp; ngực quay phải; đứng yên",
    68: "Đổi: tay phải thả ra ngoài, ngực quay trái",
    69: "Thế kết, cười",
}


def body(name):
    """hips to the side (cm), height above standing (cm), lean and chest turn (deg) at 60 Hz"""
    w = walk(np.load(OUT / f"{name}.npz")["qpos"])
    P, M, B = w["P"], w["M"], w["B"]
    pelvis = P[:, B["pelvis"]]
    middle = (P[:, B["left_shoulder_pitch_link"]] + P[:, B["right_shoulder_pitch_link"]]) / 2
    high = 100 * (0.7 * middle[:, 2] + 0.3 * pelvis[:, 2])
    lean = np.degrees(np.arctan2(middle[:, 1] - pelvis[:, 1], middle[:, 2] - pelvis[:, 2]))
    high = high + 39 * 0.7 * (1 - np.cos(np.radians(lean)))
    chest = Ro.from_matrix(M[:, B["torso_link"]]).as_euler("ZYX", degrees=True)[:, 0]
    return 100 * pelvis[:, 1], high - np.median(high[5:30]), lean, chest


def number(x, digits=0):
    x = round(float(x), digits) + 0.0
    sign = "+" if x > 0 else "−" if x < 0 else ""
    return sign + f"{abs(x):.{digits}f}".replace(".", ",")


def main():
    robots = [body(n) for n in sys.argv[1:]]
    side = 100 * gaussian_filter1d(0.5 * (B_["hip"][:, 0] + B_["sil"]), 1.5) / K
    dancer = [side, DANCER_HEIGHT, O["lean"], chest_yaw(T)]
    print("| Phách | Giây | Người múa làm gì | Hông sang bên (cm) | Cao thấp (cm) | Nghiêng (°) | Ngực xoay (°) |")
    print("|---|---|---|---|---|---|---|")
    for k, text in DOES.items():
        t = 0.09 + 0.48 * k
        cells = []
        for j in range(4):
            at = t + (0.07 if j == 1 else 0.0)  # height: at the low point, just after the beat
            values = [np.interp(at, T, dancer[j])] + [np.interp(at * 60, np.arange(len(r[j])), r[j]) for r in robots]
            text_values = [number(v) for v in values]
            if j == 0 and abs(values[0]) > 1.5 and values[0] * values[1] < 0 and abs(values[1]) > 1.0:
                text_values[1] = f"**{text_values[1]}**"
            cells.append(" / ".join(text_values))
        print(f"| {k} | {t:.2f}".replace(".", ",") + f" | {text} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
