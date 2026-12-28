# Gieo Quẻ: tinh túy nằm ở đâu, v9 còn thiếu gì, v10 sửa thế nào

Trong bài này:
- **Thấy** = nhìn trên hình phóng to. **Đo** = tính từ khung xương trong video, sau khi sửa độ nghiêng và phối cảnh của máy quay. **Đoán** = cách hiểu, chưa có gì chứng minh.
- "Trái, phải" luôn là trái, phải của người múa và của robot (ngược với người xem).
- Số cm của người múa đã nhân 0,84 cho vừa cỡ robot. Chỗ nào để nguyên cỡ người thì có ghi "cỡ người".
- "Mu tay ra khán giả" = khán giả thấy mu bàn tay. "Lòng tay ra khán giả" = khán giả thấy lòng bàn tay.
- Một phách của nhạc dài 0,47 giây.

**Các tệp**

- Video so sánh người múa, v9, v10 (có tên từng bước): `./gieo_que_goc_v9_v10.mp4`
- Chuyển động v10, đã có phần kết: `../../../scripts/out/skeleton/gieo_que_ao_den_g1_v10_ket.npz` và `../../../scripts/out/skeleton/gieo_que_ao_den_g1_v10_ket_60hz.csv`
- Kế hoạch thân và bước chân: `./than.yaml`. Kế hoạch tay: `./tay.yaml`

## 1. Nói ngắn gọn

1. **v9 múa bằng hai cánh tay. Người múa múa bằng cả người.** Người múa nhún mỗi phách một lần, bước thật, gõ gót, đá chân, nhấc gối, đi tới trước. v9 gần như không nhún, và hai bàn chân trượt trên sàn.
2. **Bàn tay có một câu riêng: khép về mình, rồi bung ra cho khán giả.** Bàn tay dựng lên, mu tay ra khán giả, như còn giấu quẻ. Sau đó hất mở lòng tay, thấp và ra ngoài. Câu này có ở bước 3, 7, 14 và 16. v9 đưa lòng tay ra ngay từ đầu, nên không còn gì để "mở".
3. **Dứt khoát là tới nơi rồi giữ. Dẻo là cổ tay đi trước.** Tay bay rất nhanh (tới 2,4 m/s), tới thế thì ở lại 0,2 tới 0,6 giây. Trên đường đi, cổ tay đi trước, bàn tay rủ theo sau.
4. **Ngực quay và nghiêng về phía tay đang làm việc.** Người múa quay ngực 25–40°. v9 không quay, nghiêng ít hơn (khoảng 60 %) và lúc nào cũng lệch trái.
5. **Một tay làm, một tay giữ.** Ở đa số các bước, tay kia nằm ngang bụng hoặc chống hông, đứng yên. Nhờ vậy khán giả biết phải nhìn tay nào.

**Số chính**

| Đo | Người múa | v9 | v10 |
|---|---|---|---|
| Hông lên xuống mỗi phách, giây 7–21 | 3,8 cm | 1,6 cm | 3,3 cm |
| Hông lên xuống so với người múa, giây 22–56 | 100 % | 20–50 % | 80–90 % |
| Độ nghiêng của hông so với người múa | 100 % | 21 % | 103 % |
| Đầu lệch sang bên so với người múa (trung vị) | – | 1,9 cm | 0,4 cm |
| Cổ tay lệch so với người múa, tính theo hướng (trung vị) | – | 3,9–5,0 cm | 1,3–1,6 cm |
| Cổ tay lệch, ở 10 % lúc tệ nhất | – | trên 8,2–9,2 cm | trên 3,1–3,7 cm |
| Bàn tay sai hướng (trung vị) | – | 14–17° | 9° |
| Tay trôi ở các chỗ giữ | 6–24 cm/s | 3–26 cm/s | 1–4 cm/s |
| Tay lúc bay nhanh nhất | 2,3–2,4 m/s | 1,6–1,7 m/s | 2,0 m/s |
| Chân trượt trong lúc đang đứng (cộng cả bài) | 0 | trái 128 cm, phải 67 cm | trái 1,7 cm, phải 1,5 cm |
| Cả hai chân cùng hở sàn | – | 5,8 % thời gian | 0 % |
| Hai bàn chân đứng cách nhau | 13 cm | 23 cm | 15 cm |

Bản v10 là hình động tính trên máy. **Chưa thử với bộ giữ thăng bằng, chưa chạy robot thật.**

**Phần v9 làm đúng, đã giữ lại:** thứ tự các bước, giờ của phần lớn các đỉnh tay, bước 1, và phần kết (tay phải giơ lên kéo xuống, rồi tay trái giơ lên kéo xuống, rồi về nghỉ).

## 2. Các chỗ v9 mất tinh túy, xếp theo mức người xem nhận ra

**1. Không nhún (cả bài).** Đo: ở giây 7–21 hông người múa lên xuống mỗi phách một lần, trung bình 3,8 cm, có lúc tới 7 cm. v9 chỉ được 1,6 cm. Từ giây 22 trở đi v9 chỉ còn 20–50 %, gần như đứng yên theo chiều dọc. Đây là lý do chính làm robot trông như người đứng vẫy tay.
*Sửa:* gối và hông đi theo đúng đường lên xuống đo được. Cao nhất ngay trước phách, thấp nhất sau phách khoảng 0,16 s.

**2. Chân trượt, không bước (cả bài).** Đo: cộng cả bài, chân trái v9 trượt 128 cm trong lúc đang chạm sàn, chân phải 67 cm. Có 5,8 % thời gian cả hai chân đều không chạm sàn. Thấy: v9 không gõ gót, đá chân thì mũi chân chúi xuống, không nhấc gối, không đi tới trước; hai chân đứng rộng 23 cm, người múa chỉ khoảng 13 cm.
*Sửa:* đặt lại toàn bộ bước chân. Chân đứng không trượt. Xem mục 4.

**3. Ngực không quay, lúc nào cũng lệch trái.** Đo: ngực người múa nghiêng phải 13° (9,2 s), trái 11° (13,6 s), phải 15° (20,6 s); v9 chỉ được khoảng 60 % và lúc nào cũng lệch trái thêm 2–4°. Người múa quay ngực sang phải 25–40° ở 9,0–9,4; 12,9; 16,6–17,0; 20,3–20,7; 26,2; 33,7; 38,0–38,4 và 45–46 s; quay sang trái ở 10,0; 13,6–14,0; 27,0 và 34,7 s. v9 không quay lần nào.
*Sửa:* quay ngực theo bảng này, bỏ phần lệch trái, và đặt đầu robot đúng bên của đầu người múa. Độ nghiêng của ngực thì v10 vẫn chỉ khoảng 60 % như v9, lý do ở mục 10.

**4. Hông không nghiêng.** Đo: hông người múa nghiêng tới ±11°. v9 chỉ khoảng một phần năm.
*Sửa:* hông nghiêng đúng cỡ đo được.

**5. Bàn tay mất câu "khép rồi bung".** Thấy: ở 7,2–7,3; 8,1; 14,7–14,8; 15,7; 27,8–27,97 và 35,5 s bàn tay dựng lên với *mu tay* ra khán giả, ngay sau đó mới hất ra lòng tay. v9 đã để lòng tay ra khán giả trước khi hất. Ở 7,2 s v9 còn không giơ tay phải lên.
*Sửa:* thêm các thế "dựng tay, mu tay ra ngoài" trước mỗi cú mở.

**6. Các thế chính sai hình.** Thấy và đo:
- Chắp tay: hai tay v9 cách nhau 5–11 cm và cao quá; không có nhịp gập xuống rồi dựng lên giữa các lần khấn.
- Đập đồng xu: v9 thiếu cú đập thứ ba (17,82 và 21,62 s), và ở cú này lòng tay phải của v9 không ngửa.
- Chữ V xin trời: tay v9 cong thành chữ U, lòng tay quay vào nhau.
- Biết nói sao: tay v9 cao và xa quá, lệch tới 13 cm.
- Tấm lòng: v9 tới trễ khoảng 0,2 s.
- Thái dương: v9 không chạm tới thái dương.
*Sửa:* đặt lại từng thế, xem mục 6.

**7. Chỗ giữ không giữ.** Đo: ở thế chữ V, thế chống hông và thế tấm lòng, tay v9 vẫn trôi, có lúc 20–26 cm/s.
*Sửa:* giữ thật, còn 1–4 cm/s.

**8. Mắt và đầu.** Thấy: người múa nhìn theo tay phải (5,6–6,8 s), quay mặt hẳn sang phải (25,8–26,3 và 33,4–33,9 s), cúi đầu tinh nghịch khi chống hông (22,0–23,0 s), ngửa mặt cười (17,4–18,3 và 41,4–42,6 s). v9 không có các chỗ này.
*Sửa:* robot không có cổ, nên dùng ngực. Xem mục 5.

**Nếu chỉ làm được ba việc thì theo thứ tự này:** nhún (điểm 1), chân bước thật (điểm 2), ngực quay và nghiêng theo tay (điểm 3).

## 3. Luật chung của điệu múa này

- **Nhún.** Đo: mỗi phách một lần, cao nhất ngay trước phách, thấp nhất sau phách 0,16 s. Đoạn 7–21 s nhún mạnh nhất. Bốn lần bật cao nhất: 11,0; 11,95; 18,55 và 19,5 s (vai lên tới 9 cm).
- **Tay tới trước phách.** Đo: hai tay chắp dựng lên trước phách 0–0,05 s, gập xuống sau phách khoảng 0,16 s, cùng lúc với cú nhún. Tay và gối cùng đi xuống.
- **Khép rồi bung.** Xem mục 1, điểm 2. Trước khi mở luôn có một thoáng khép.
- **Cổ tay đi trước.** Thấy: khi tay đi lên thì cổ tay lên trước, ngón tay còn rủ xuống. Khi tay kéo xuống thì khuỷu xuống trước, bàn tay còn ở trên cao (53,63–53,70 và 55,47–55,60 s).
- **Một tay làm, một tay giữ.**
- **Chỗ giữ thật.** 5,76–6,08 (gieo ra); 11,2–11,5 và 18,7–19,05 (xin trời); 12,15–12,55; 19,7–19,95 và 22,05–23,7 (chống hông); 28,8–29,37 và 36,35–36,97 (tấm lòng); 29,9–31,2 (chống hông). Ngoài các chỗ này tay luôn đi.
- **Lặp lại thì giống hệt.** Bước 6 lặp bước 4, 7 lặp 3, 9 lặp 5, 10 lặp 8, 16 lặp 12–15, 20 lặp 17–19. v10 dùng chung một bộ thế cho các bước lặp, chỉ đổi chỗ nào người múa thật sự làm khác.

**Nhạc (đo từ tiếng trong video):** 128 phách mỗi phút. Phách rơi ở 0,325 + 0,4687 × k giây. Mở đầu rất nhỏ, nhạc vào mạnh ở 7,35 s. Ba chỗ nhạc ngắt: 21,4–21,9; 35,5–36,4 và 49,1–51,4 s.

**Máy quay (đo):** đứng yên, nghiêng 3,0°, cách khoảng 10,7 m. Người múa to dần khi đi tới trước ở bước 21. Các số trong bài đã bỏ hai ảnh hưởng này.

## 4. Chân làm gì

**Người múa.** Thấy: có năm kiểu.
1. **Gõ gót** (bước 2, 3, 7, 13, 16): chân bên phía tay mở đưa ra, gót chạm sàn, mũi chân hếch lên. Sức nặng vẫn ở chân kia. Đây là cách người múa "chỉ" cho khán giả nhìn bên nào.
2. **Kiễng gót, gối khép vào** (bước 5 và 9, lúc chống hông): sức nặng ở chân trái.
3. **Bước chéo và đá** (bước 11 và 15): phải ra trước, trái đá sang bên, trái ra trước, phải đá sang bên, phải lùi, trái về. Mỗi lần một phách.
4. **Bước ngang hai bước** (bước 17, 19, 20): đi về phía tay đang rải, chân kia khép theo.
5. **Đi tới trước** (bước 21): bốn bước, hai chân gần như trên một đường thẳng, có một bước chéo. Khoảng 2 m (cỡ người). Rồi hai lần **nhấc gối** cao ở phần kết (53,93 và 55,70 s).

Chân đứng yên thật sự ở: 8,9–10,7; 13,3–14,4; 16,4–18,3; 20,9–22,1; 35,3–37,1; 38,8–40,8; 42,6–44,5; 46,35–48,3 và 52,4–53,65 s. Đó cũng là lúc tay làm việc khó: chắp tay, đập đồng xu, thái dương.

**v9.** Chân lơ lửng hoặc trượt. Khi đá, mũi chân chúi xuống. Không có chỗ nào gõ gót.

**v10.** 57 lần nhấc chân và 4 lần kiễng gót, ghi trong `feet_plan.yaml`. Luật:
- Đi ngang: đúng cỡ (× 0,84), mỗi bước không quá 0,45 m. Hai bước ngang của robot ngắn hơn: 0,58 m thay cho 0,71 m, vì cổ chân robot chỉ nghiêng được 15°.
- Đi tới trước: rút ngắn còn khoảng 0,7 m (người múa khoảng 1,7 m sau khi nhân 0,84). Bước dài hơn thì robot phải khuỵu gối rất sâu.
- Không bắt chéo chân. Hai chân đi nối nhau trên một đường.
- Chân đứng không trượt.
- Lúc một chân nhấc, lực đỡ đã nằm trong đế chân kia (55 trên 57 lần; hai lần còn lại lệch nhiều nhất 14 mm).
- Trọng tâm thì chưa tới nơi. Ở các bước ngang nhanh, lúc nhấc chân trọng tâm còn cách đế chân đứng tới 15 cm. Đây là bước có đà, giống như đi bộ: robot không thể dừng lại giữa bước.
- Cú đá treo trong không khí, cổ chân lên 10–12 cm, mũi chân hếch lên. Gối nhấc cao: bàn chân lên 26–28 cm.
- Chân rời sàn từ từ. Gối còn 8 chỗ gập duỗi nhanh (tới 8,5 rad/s), đều là bước nhanh thật.

| Giờ (s) | Người múa | Robot v10 |
|---|---|---|
| 5,4–6,4 | gót phải ra ngoài xa, rồi về | gót phải ra 23 cm, rồi về |
| 7,0–8,8 | gót phải ra trước bên phải, về; gót trái ra trước, về | như vậy |
| 10,9–13,3 | chân trái xoay ra; bước sang trái; kiễng gót phải; chân trái về | như vậy |
| 14,5–16,3 | như 7,0–8,8, chân phải nhấc cao 15 cm | như vậy |
| 18,1–20,9 | như bước 5 | như vậy |
| 22,1–24,9 | phải trước, trái đá, trái trước, phải đá, phải lùi, trái về | như vậy |
| 25,8–27,9 | gót phải sang phải, về; gót trái sang trái, về | như vậy |
| 29,6–32,4 | như 22,1–24,9, rộng hơn | như vậy |
| 33,3–35,2 | như 25,8–27,9 | như vậy |
| 37,1–38,8 | hai bước sang phải | như vậy |
| 40,8–42,5 | hai bước sang trái | như vậy |
| 44,5–46,3 | hai bước sang phải | như vậy |
| 48,3–50,0 | hai bước sang trái | như vậy |
| 50,3–52,4 | đi tới trước, bốn bước rồi khép | như vậy, ngắn hơn |
| 53,7–54,3 | nhấc gối trái | như vậy, thấp hơn một chút |
| 55,4–56,15 | nhấc gối phải, gối hướng sang trái | như vậy |

## 5. Robot không có cổ, không nhún vai, tay ngắn, ngón tay cứng: lấy gì thay

| Người múa | Robot làm bằng | Ghi chú |
|---|---|---|
| Nhìn theo tay | quay ngực cùng phía | 14–33° |
| Quay mặt hẳn sang bên (90°) | quay ngực 28° (trong đó hông 10°) | không hơn được, vì quay nữa thì mất hình cánh tay |
| Cúi đầu tinh nghịch khi chống hông | cúi ngực 9–14° ở 22,1–22,9 s | đo: đầu người múa cúi 15–30° |
| Ngửa mặt cười | ngả ngực 3–4° | |
| Đầu đứng giữa trong khi thân uốn | nghiêng eo cho đầu robot về đúng bên | đầu lệch người múa trung bình 0,4 cm (v9: 1,9) |
| Vai nhún lên khi giơ tay (4–6 cm) | không có | tay giơ cao thấp hơn người múa 4–6 cm |
| Cánh tay dài | cùng *hướng* của bắp tay, cẳng tay, bàn tay | cánh tay robot chỉ bằng 81 % của người múa (đã nhân 0,84) |
| Tay chạm thái dương, trán, qua đầu | đặt theo đầu của robot, không theo số cm của người múa | nếu chỉ chép hướng thì tay robot nằm ngang cằm |
| Nắm tay, chỉ một ngón | không có | ngón tay cao su luôn cong, nên bàn tay úp trông như móc xuống |

**Uốn chữ S ở bước 17 và 20.** Đo: khi rải sang phải, hông người múa đi phải, vai phải hạ xuống, thân lại ngả trái, đầu ở giữa. Robot chỉ có một khớp nghiêng ở eo nên không uốn được như vậy. v10 giữ đầu đúng chỗ, còn thân thì gần thẳng.

## 6. Từng bước

### Bước 1. Xin quẻ (0 – 5,05 s)
- **Ý (đoán):** thầy bói làm phép. Một tay giữ, một tay vẽ sóng.
- **Thấy, tay:** cẳng tay trái dựng cạnh mặt, đứng yên. Tay phải lên xuống như sóng: xuống tới bụng thì lật ngửa (0,4–0,6; 1,5–1,7; 2,7–3,0; 4,1–4,4), rồi cổ tay lên trước, bàn tay rủ theo, tới dưới cằm thì ngón tay dựng lên (0,95–1,05; 2,3; 3,65; 5,07).
- **Thấy, thân:** hai chân khép. Hông sang phải khi tay phải ở dưới, sang trái khi tay phải ở trên.
- **Đo:** hông đi 3–5 cm mỗi bên. Nhạc còn nhỏ nên nhún nhẹ.
- **v9:** tay đúng, và bạn thích bản này. Thiếu nhún.
- **v10:** giữ tay của v9 (chỉ khác khoảng 2–3 cm). Thêm hông, nhún và đầu.

### Bước 2. Gieo quẻ (5,05 – 7,0 s)
- **Ý (đoán):** lắc quẻ dưới cằm, rồi gieo ra trước mặt mọi người.
- **Thấy, tay:** hai nắm tay lắc dưới cằm (5,3–5,47). Bung ra ở 5,6. **Giữ** từ 5,73 tới 6,13: khuỷu cong, lòng tay ra khán giả. Úp xuống (6,2–6,3). Rồi cổ tay kéo về trước, bàn tay rủ theo, khuỷu phải bè ra (6,4–6,7). Thấp ở 6,8–6,9.
- **Thấy, chân và thân:** gót phải gõ ra ngoài xa, sức nặng ở chân trái. Mặt nhìn sang phải khoảng 30°.
- **Đo:** hai tay tới chỗ trong 0,15 s, sau đó đứng gần như yên 0,3 s. Đây là dấu chấm than đầu tiên của bài.
- **v9 thiếu:** gõ gót; lòng tay; đoạn cổ tay kéo về; quay ngực.
- **v10:** gót phải ra 23 cm; ngực quay phải 14°; hai lòng tay ra khán giả; giữ thật (1 cm/s).

### Bước 3. Bày quẻ (7,0 – 8,9 s)
- **Ý (đoán):** "đây, mời xem". Giấu một chút rồi mở ra.
- **Thấy, tay phải:** nằm ngang (7,03–7,13), dựng lên với **mu tay ra khán giả** (7,17–7,30), rồi hất mở lòng tay, thấp, ra ngoài bên phải (7,37–7,47), gập về (7,5–7,6). Tay trái nằm ngang bụng, đứng yên.
- **Thấy, tay trái:** cùng câu đó: ngang (8,0), dựng, mu tay ra ngoài (8,07–8,17), đổ ra trước (8,2), lòng tay ngửa (8,27–8,37), gập về (8,5).
- **Thấy, chân:** gót chân cùng bên gõ ra trước đúng lúc tay mở.
- **Đo:** vai nghiêng 18° về bên phải lúc 7,4 s, rồi 14° về bên trái lúc 8,2 s.
- **v9 thiếu:** không giơ tay phải ở 7,2 s; không có mu tay trước khi mở; vai nghiêng ngược; cổ tay lệch 4–10 cm.
- **v10:** đủ ba nhịp dựng, hất, gập. Gót gõ cùng lúc. Ngực quay phải 16° rồi trái 15°.

### Bước 4. Chắp tay khấn (8,9 – 10,75 s)
- **Ý:** cầu bên phải, giữa, bên trái.
- **Thấy, tay:** hai lòng tay ép vào nhau, khuỷu bè ngang. Mỗi bên một nhịp: dựng lên đúng phách, rồi **cả hai tay cùng lật ra trước và chúc xuống** giữa hai phách. Dựng: 9,10–9,27 (vai phải); 9,50–9,67 (giữa); 10,07–10,17 (bên trái). Chúc: 9,37 và 9,87. Tách ra ở 10,3.
- **Thấy, thân:** ngực quay theo hai tay. Chân đứng yên cả bước.
- **Đo:** ngực nghiêng phải 13° ở 9,2 s, nghiêng trái 8° ở 10,1 s.
- **v9 thiếu:** nhịp lật xuống; hai tay cách nhau 5–11 cm và cao quá; ngực không quay; cổ tay lệch 6–10 cm.
- **v10:** hai bàn tay cách nhau 3–5 cm (chừa 3 cm để không va). Có thế "mũi tay ra trước" ở giữa để hai tay lật cùng nhau. Ngực quay từ phải 26° sang trái 22°.

### Bước 5. Xin trời (10,75 – 12,75 s)
- **Ý:** vung tay xin trời, rồi chống hông chờ. Cú vung ở khoảng 11,1 s là động tác thật.
- **Thấy, tay:** nắm tay chúi xuống lấy đà (10,8), phóng lên (10,9), tới chữ V ở 11,17–11,23, **giữ tới 11,50**. Tay phải bẻ ngược cổ tay, lòng tay ngửa như đỡ trời. Tay trái thẳng, lòng tay ra khán giả. Rồi hai khuỷu gập, đầu ngón tay trái chạm thái dương (11,80). Hai bàn tay úp xuống, chìm như ấn hơi (11,9–12,0). Chống hông 12,1–12,6.
- **Thấy, chân và thân:** chân trái xoay mũi ra, hông sang phải khi giơ tay. Khi chống hông: sức nặng sang trái, gót phải kiễng, gối khép vào.
- **Đo:** lần bật cao nhất bài: vai lên 9 cm. Hai cánh tay lên tới nơi trong 0,3 s.
- **v9 thiếu:** tay cong thành chữ U, lòng tay quay vào trong; không giữ; không kiễng gót.
- **v10:** chữ V thẳng, giữ thật; bàn tay trái tới ngang mắt; có kiễng gót.

### Bước 6. Chắp tay khấn, lần hai (12,75 – 14,5 s)
- Như bước 4. Giờ: dựng 12,95; 13,35–13,40; 13,80–13,87. Chúc 13,13 và 13,57. Tách 13,93–14,0.
- **Đo:** ngực nghiêng trái 11° ở 13,6 s.
- **v10:** dùng lại đúng các thế của bước 4.

### Bước 7. Bày quẻ, lần hai (14,5 – 16,5 s)
- Như bước 3, có ba chỗ khác. Lúc giơ tay phải thì đầu cúi sâu và chân nhấc cao 15 cm (14,75). Tay phải mở lâu hơn (tới 15,03). Tay trái dựng ở cằm như gửi một nụ hôn (15,67–15,73), rồi đưa **thẳng ra trước** chứ không ra ngoài (15,80).
- **v9 thiếu:** giống bước 3; thêm chỗ cúi đầu.
- **v10:** cúi ngực 7–9° lúc 14,6–15,1 s; tay trái đi từ cằm ra trước.

### Bước 8. Đập đồng xu (16,5 – 18,4 s)
- **Ý (theo bạn):** hai bàn tay cùng ngửa, mu tay phải đập xuống lòng tay trái.
- **Thấy, tay:** tay trái là cái khay, nằm ngang, ngửa. Tay phải giơ lên cạnh đầu, mu tay ra khán giả (16,75), rồi **đập ba lần**: bên phải 16,90; giữa 17,40; thấp bên trái 17,82. Giữa lần hai và lần ba, tay phải đưa lên miệng, lòng tay vào mặt (17,57), như thổi vào đồng xu.
- **Thấy, thân:** hai chân đứng yên. Ngực quay phải ở cú đầu, về giữa, rồi sang trái. Mặt ngửa cười từ 17,4 s.
- **Đo:** ngực nghiêng phải 12,5° ở 16,6 s; nghiêng trái 9,5° ở 17,5 s.
- **v9 thiếu:** cú đập thứ ba; ngực không quay.
- **v10:** đủ ba cú. Cả ba cú hai lòng tay đều ngửa. Hai bàn tay cách nhau 3–4,5 cm khi đập, không chạm nhau thật.

### Bước 9. Xin trời, lần hai (18,4 – 20,2 s)
- Như bước 5. Chữ V tới ở 18,70, giữ tới 19,05. Tay trái ở trán 19,37. Úp xuống 19,50. Chống hông 19,7–19,95, ngắn hơn lần trước. Kiễng gót phải ba lần nhỏ (18,2; 19,7; 20,1).
- **v10:** dùng lại các thế của bước 5.

### Bước 10. Đập đồng xu, lần hai (20,2 – 21,9 s)
- Như bước 8. Đập ở 20,60; 21,10; 21,62. Tay lên miệng ở 21,37.
- **Đo:** ngực nghiêng phải 15° ở 20,6 s, nhiều nhất bài. Rồi nghiêng trái 8° ở 21,6 s. Nhạc ngắt ngay sau cú đập cuối.
- **v9 thiếu:** cổ tay lệch 8–10 cm, là một trong những chỗ xa nhất.

### Bước 11. Chờ kết quả (21,9 – 24,1 s)
- **Ý (đoán):** chờ quẻ, tinh nghịch.
- **Thấy:** hai tay chống hông **đứng yên**. Đầu cúi, mắt nhìn xuống chân (22,0–23,0), rồi ngẩng lên. Chỉ có chân và hông múa: phải trước 22,4; trái đá rộng 22,9; trái trước 23,35; phải đá nhỏ 23,9.
- **Đo:** cú đá trái ra 35 cm, cú đá phải 15 cm (cỡ người). Hông nghiêng 8° mỗi lần đá.
- **v9 thiếu:** chân; tay chống hông lệch 7–9 cm; không cúi.
- **v10:** đủ sáu bước. Cú đá treo trong không khí, mũi chân hếch. Cúi ngực 9–14°.

### Bước 12. Vỗ cánh (24,1 – 25,4 s)
- **Ý:** chim bay.
- **Thấy:** hai tay rời hông, quét thấp ra ngoài, rồi vỗ: lên 24,25; xuống 24,40; lên 24,65; xuống 24,86; lên 25,12; xuống 25,35. **Khuỷu ở thấp**, chỉ cẳng tay và bàn tay vỗ. Lúc lên: lòng tay ra khán giả, ngón mềm. Lúc xuống: bàn tay ngang, úp.
- **Đo:** bàn tay đi sau cẳng tay khoảng 0,05 s. Đó là chỗ làm ra cái dẻo.
- **v9 thiếu:** cánh cao và thẳng quá.
- **v10:** khuỷu thấp; bàn tay trễ 0,03 s.

### Bước 13. Chỉ trời, chỉ đất (25,4 – 27,5 s)
- **Thấy:** hai tay gom ở bụng, mặt quay sang phải (25,7). Tay trái đi lên **ngang qua ngực, qua miệng, qua đỉnh đầu**, cổ tay đi trước, bàn tay úp (25,9–26,1). Tới đỉnh thì ngón dựng, lòng tay ra khán giả (26,2–26,35), tay phải dang ngang. Rồi gom lại (26,75) và làm ngược bên: tay phải đi lên *cạnh* đầu, ngón rủ thẳng xuống (26,9–27,1), tới đỉnh ở 27,23.
- **Thấy, chân:** gõ gót về phía tay ngang.
- **Đo:** mặt quay sang phải gần 90° ở 25,8–26,3 s. Hông nghiêng 9° về một bên, rồi 10° về bên kia. Cổ tay đi từ ngực lên quá đầu trong 0,17 s.
- **v9 thiếu:** gõ gót; quay ngực; bàn tay không rủ.
- **v10:** tay trái đi qua ngực, miệng, mắt rồi đỉnh đầu của robot, đúng thứ tự và đúng giờ. Ngực quay phải 28° rồi trái 22°.

### Bước 14. Biết nói sao (27,5 – 28,8 s)
- **Ý (theo bạn):** hai lòng bàn tay mở, hướng ra khán giả, như không biết nói sao.
- **Thấy:** tay phải rủ từ cổ tay (27,6–27,67), nằm ngang (27,73), dựng lên với mu tay ra ngoài (27,8–27,97), rồi **bung** xuống thấp, lòng tay ra khán giả (28,03). Tay trái vẫn chống hông, xoay ra **sau tay phải khoảng 0,1 s** (28,13–28,27). Giữ tới 28,33.
- **Đo:** hai tay ở thấp, ngang hông, ngón chúc xuống và ra ngoài.
- **v9 thiếu:** lệch nhiều nhất bài (10–13 cm). Tay v9 cao và đưa ra trước quá.
- **v10:** đúng thứ tự: phải trước, trái sau. Hai lòng tay ra khán giả, giữ tới 28,35 s.

### Bước 15. Tấm lòng (28,8 – 31,6 s)
- **Thấy:** hai tay đưa lên (28,6), đặt chồng lên nhau trước ngực, sát cổ, tay trái ở ngoài, mu tay ra khán giả, hai ngón cái dựng lên. **Giữ 28,73–29,37.** Rồi trượt xuống (29,45–29,6) và chống hông (29,9). Chân làm như bước 11, rộng hơn: trái đá 35 cm (30,43), phải 25 cm (31,3), cỡ người.
- **v9 thiếu:** tới trễ 0,2 s, tay còn trôi 19–22 cm/s.
- **v10:** tới đúng giờ, cao hơn, giữ thật (1 cm/s). Hai bàn tay cách nhau 3 cm theo chiều trước sau.

### Bước 16. Lặp lại 12, 13, 14, 15 (31,6 – 37,1 s)
- **Vỗ cánh:** lên 31,73; 32,12; 32,57. Xuống 31,88; 32,32; 32,81.
- **Chỉ trời chỉ đất:** tay trái qua mặt 33,47–33,55, đỉnh 33,77–33,9. Tay phải 34,4–34,5, đỉnh 34,73–34,8.
- **Biết nói sao:** tay phải dựng 35,40–35,53, bung 35,57–35,67. Tay trái mở 35,67–35,80. Giữ tới 35,93.
- **Tấm lòng:** giữ 36,33–36,95.
- **Khác lần đầu:** tay phải không giơ lên cao trước khi bung mà gom ở bụng (35,1–35,27). Hai chân đứng yên từ 35,3 s.
- **v10:** dùng lại các thế cũ, đổi chỗ này.

### Bước 17. Rải ra bên phải (37,1 – 38,9 s)
- **Ý:** xua đi, rải ra.
- **Thấy:** hai bước sang phải. Mỗi bước tay phải rải ra ngang, lòng tay úp, năm ngón xòe (37,33–37,5 và 38,13–38,4). Tay trái theo ở bụng. Giữa hai lần tay rút về thành nắm lỏng (37,6–37,87), rồi **cổ tay ra trước, bàn tay còn quặp vào trong** (37,83–37,9), hất ra. Mặt nhìn theo tay phải.
- **Đo:** ngực quay phải 25–40°. Bàn tay lật từ trong ra ngoài trong khoảng 0,1 s.
- **v9 thiếu:** chân trượt; không quay ngực; bàn tay cứng, không quặp.
- **v10:** hai bước thật; ngực quay 28–30°; có thế "cổ tay ra trước".

### Bước 18. Nghĩ, là mình (38,9 – 40,7 s)
- **Ý:** chỉ thái dương (nghĩ), chạm vai (là mình).
- **Thấy:** hai tay quét thấp ra ngoài (38,93), dựng lên, lòng tay ra khán giả (39,07–39,27), đầu ngón tay **chạm hai thái dương**, khuỷu cao ngang vai (39,33–39,5). Rồi hạ xuống vai (39,7–39,9), lật ngửa, buông xuống (40,0–40,13). Hông sang phải ở thái dương, sang trái ở vai. Chân đứng yên.
- **v9 thiếu:** tay không tới thái dương; khuỷu thấp.
- **v10:** đầu ngón tay robot ở ngang mắt, sát hai bên đầu. Khuỷu ngang vai.

### Bước 19. Rải ra bên trái (40,7 – 42,7 s)
- Gương của bước 17: tay trái ngang 40,93–41,2; rút 41,33–41,6; hất 41,77; ngang 41,9–42,2. Mặt cười, hơi ngửa ra sau.
- **v10:** ngực quay trái 20°, ngả 3°.

### Bước 20. Lặp lại 18, 17, 18, 19 (42,7 – 50,3 s)
- **Thái dương:** 43,0–43,2 và 46,8–47,0. **Vai:** 43,4–43,6 và 47,3–47,5.
- **Rải phải:** 44,6–44,95 và 45,55–45,9. **Rải trái:** 48,5–48,75 và 49,4–49,75.
- **Khác lần đầu:** tay trái ở bụng cao hơn; ở lần rải phải thứ hai ngực ngả trái tới 8°.
- **v10:** dùng lại các thế.

### Bước 21. Vung tay chào (50,3 – 52,2 s)
- **Ý (đoán):** dọn chỗ, bước ra chào.
- **Thấy:** đi tới trước bốn bước, hai chân trên một đường, hông quay trái tới 35° rồi về. Tay phải vung thấp sang phải (50,4–50,7), tay trái vung ngang sang trái, lòng tay úp (51,07–51,47). Nhạc ngắt ở đoạn này, nên bước chân là nhịp.
- **Đo:** đi khoảng 2 m (cỡ người). Vai nghiêng phải 17° rồi trái 19°.
- **v9 thiếu:** đứng tại chỗ.
- **v10:** đi tới trước khoảng 0,7 m, hông quay 27°.

### Bước 22. Quay dây bên phải (52,2 – 54,0 s)
- **Thấy:** tay trái chống hông, năm ngón xòe. Tay phải: khuỷu lên trước, cẳng tay dựng lên, bàn tay còn gập ra trước (52,3–52,5), rồi đứng thẳng (52,6). Khuỷu hạ xuống theo cú nhún, nắm tay cạnh đầu (52,7–53,0). Lên lại (53,2–53,4). Mở lòng tay ra khán giả (53,43–53,57). **Kéo xuống: khuỷu trước, bàn tay sau** (53,63–53,90).
- **Đo:** khuỷu xuống trước bàn tay khoảng 0,1 s.
- **v9 thiếu:** tay lúc nào cũng gập; không có cú "khuỷu trước".
- **v10:** đủ các nhịp này.

### Bước 23. Quay dây bên trái (54,0 – 55,4 s)
- **Thấy:** như bước 22 với tay trái; gối trái nhấc cao lúc đổi tay (53,93). Tay phải duỗi chéo xuống, ra ngoài, tạo thành một đường chéo dài với tay trái (54,4–55,1). Người ngả phải 10°.
- **v9 thiếu:** nhấc gối; đường chéo.
- **v10:** chân trái nhấc 26 cm; có đường chéo; tay trái mở ở 55,3 rồi kéo xuống khuỷu trước.

### Bước 24. Kết (55,4 – hết)
- **Thấy:** gối phải nhấc lên, hướng sang trái, cả người quay trái khoảng 40° (55,70). Hai tay buông xuống. Chân đặt xuống ở 56,15.
- **Theo ý bạn:** tới đây là hết. Hai tay đi thẳng về nghỉ, không lặp lại, không đi ngược.
- **v10:** chân phải xuống ở 56,15 s, tay về nghỉ trong 1,1 s, đứng yên từ khoảng 57 s.

## 7. Robot được sửa bằng gì

- `feet_plan.yaml`: từng bước chân. Chân nào, nhấc lúc nào, đặt lúc nào, đặt ở đâu, cao bao nhiêu, gót chạm hay cả bàn chân chạm.
- `make_body.py` đọc các đường đo của người múa và `feet_plan.yaml`, rồi viết ra `than.yaml`. Các bảng quay ngực, cúi, chỗ giữ nằm ở đầu tệp này. Muốn sửa thân thì sửa ở đây, đừng sửa `than.yaml` bằng tay.
- `than.yaml`: hông sang bên, hông xuống, hông nghiêng, hông quay, ngực quay, ngực nghiêng, ngực cúi. Kèm các bước chân.
- `tay.yaml`: các thế tay có tên, và giờ của từng thế. Bước lặp dùng lại cùng một thế.
- `whole_body_steps.py`: bản sao có thêm bước chân của `whole_body.py`. Nó đặt chân, tính đường đi của trọng tâm sao cho điểm tựa nằm trong bàn chân đang đứng, giải hai chân, rồi giải hai tay. Tay không được chạm thân, hai bàn tay cách nhau ít nhất 3 cm.

**Đi theo người múa giữa các thế.** Thế trong `tay.yaml` cho biết *ý nghĩa*: lòng tay hướng đâu, tay chạm vào đâu. Giữa hai thế, bắp tay và cẳng tay của robot đi theo đúng *hướng* đo được của người múa (`follow.py`). Nhờ vậy đường đi giống người múa mà không cần đặt hàng trăm thế. Ở các thế có nghĩa là "chạm" (thái dương, trán, tim, chắp tay, đồng xu) thì robot theo thế nhiều hơn theo số đo, vì tay robot ngắn hơn.

**Làm lại từ đầu:**

```bash
cd .
export PYTHONPATH=../../../scripts MUJOCO_GL=egl OMP_NUM_THREADS=2
P=python
nice -n 10 $P make_body.py feet_plan.yaml than.yaml
nice -n 10 $P whole_body_steps.py gieo_que_ao_den_g1_follow_polished --body than.yaml --arms tay.yaml --out out/v10_final.npz --steps 180
nice -n 10 $P export.py out/v10_final.npz gieo_que_ao_den_g1_v10_ket

# kiểm tra và làm video
nice -n 10 $P check_all.py gieo_que_ao_den_g1_v9_ket gieo_que_ao_den_g1_v10_ket
nice -n 10 $P wishes.py gieo_que_ao_den_g1_v9_ket gieo_que_ao_den_g1_v10_ket
nice -n 10 $P compare_video_walk.py ../../../scripts/out/source/gieo_que_ao_den.mp4 --skeleton gieo_que_ao_den --robots "v9=gieo_que_ao_den_g1_v9_ket" "mới=gieo_que_ao_den_g1_v10_ket" --steps ../../../scripts/gieo_que_ao_den_ten_buoc.yaml --sound song.wav --out gieo_que_goc_v9_v10.mp4 --wide
```

Dựng lại mất khoảng 7 phút khi máy đang bận. Thư mục này là thư mục tạm, máy khởi động lại có thể mất. Muốn giữ thì chép vào dự án: `whole_body_steps.py`, `balance.py`, `body_stage.py`, `arms_stage.py`, `follow.py`, `polish_fast.py`, `route_fast.py`, `make_body.py`, `lib.py`, `check_all.py`, `export.py`, `compare_video_walk.py`, ba tệp `.yaml` (`feet_plan`, `than`, `tay`) và ba tệp số đo `her_arms.npz`, `her_curves.npz`, `world.npz`.

`compare_video_walk.py` giống `compare_video.py`, chỉ thêm một điều: máy quay đi theo robot một phần khi robot đi tới trước, để chân không ra khỏi hình.

## 8. Kiểm tra bằng số

Đo bằng `check_all.py`, `press.py`, `soles.py`, `jitter.py`, trên đúng tệp đã giao.

| Kiểm tra | v9 | v10 |
|---|---|---|
| Bắp tay với ngực | lún vào ngực: trái 19 mm, phải 4 mm | không chạm, chỗ gần nhất còn 6 mm |
| Cẳng tay, bàn tay với thân và chân | gần nhất 32 mm | gần nhất 32 mm |
| Hai bàn tay | gần nhất 32 mm | gần nhất 32 mm |
| Hai chân | gần nhất trên 80 mm | gần nhất 25 mm (51,2 s) |
| Khớp nhanh nhất | 13,9 rad/s, 6 khung hình trên 12 | 10,6 rad/s, không khung nào trên 12 |
| Tay nhảy sang thế khác | không | không |
| Chỗ thấp nhất của đế chân | dưới sàn 1,5 mm | trên sàn 0,9 mm |
| Điểm tựa nằm trong đế chân đang đứng | 64,5 % thời gian | 99,6 %; tệ nhất ra ngoài 9 mm trong 1 khung hình |
| Trọng tâm nằm trên đế chân | 63 % | 78 % |
| Độ bám sàn cần có (lực ngang chia lực đứng) | trên 0,67 ở 1 % lúc tệ nhất | nhiều nhất 0,29 |
| Khớp còn cách giới hạn | 0° | ít nhất 0,6° |
| Tay run | 0,2–0,4 mm | 0,2–0,3 mm |
| Độ gắt của tay (jerk, 99 %) | 684 rad/s³ | 1384 rad/s³ |

**Những điều bạn đã dặn, đo lại trên v10** (1 = đúng hướng hoàn toàn)

- **Đập đồng xu:** cả sáu cú, hai lòng tay đều ngửa (0,91–1,00). Ở v9, tay phải trong cú thứ ba chỉ 0,26 và 0,32.
- **Biết nói sao:** hai lòng tay hướng ra khán giả (0,88–0,98; v9: 0,77–0,89).
- **Kết:** tay phải lên cao nhất ở 52,6 s rồi kéo xuống, tay trái lên cao nhất ở 55,3 s rồi kéo xuống, rồi đi thẳng về nghỉ. Tay đứng yên từ 57,0 s.
- **Bước 1:** tay như v9. **Cú nhanh ở 11,1 s:** vẫn giữ.
- **Bước cười:** không có trong bài này, xem câu hỏi 3.

**Đọc bảng trên thế nào**

- **Trọng tâm 78 % là bình thường:** lúc bước, trọng tâm phải rời chân này trước khi tới chân kia. Cái phải ở trong đế chân là điểm tựa. Các bước ngang nhanh dựa vào đà (xem mục 4), nên bộ giữ thăng bằng sẽ khó nhất ở đó.
- **Tay v10 gắt gấp đôi v9** vì v10 bay nhanh và dừng thật như người múa. Tay không run.
- Công cụ có đánh dấu 31 khung hình "tay quay nhanh" ở bảy chỗ (14,13; 23,88; 26,43; 27,30; 31,38; 33,52; 34,78 s). Đã xem từng chỗ: đều là lúc tay người múa cũng rơi xuống hoặc vung lên, không có chỗ nào tay đổi sang thế khác.

## 9. Điều chưa chắc

- **Chiều sâu.** Video chỉ có một máy quay. Tay đưa ra trước bao nhiêu là *tính* từ độ dài cánh tay bị rút ngắn trên hình, không phải đo. Sai số có thể 5–10 cm.
- **Góc quay ngực.** Tính từ bề rộng vai và nhìn hình. Sai số khoảng 5–8°.
- **Bàn chân.** Quần ống rộng che cổ chân. Giờ nhấc và đặt chân đúng trong khoảng 0,05 s; chỗ đặt đúng trong khoảng 3 cm.
- **Điểm tựa** là ước lượng từ mô hình, với trọng lượng của mô hình. Robot thật có thể khác.
- **Ý nghĩa** của các bước 1, 2, 3, 11, 15 và 21 là đoán, theo lời bài và dáng người múa.
- **Từ 56,2 s** người múa chuyển sang động tác khác. Bản v10 không dùng đoạn này. Hình người múa trong video so sánh đứng lại ở 56,13 s.

## 10. Chỗ v10 vẫn chưa giống

- Tay robot ngắn hơn và vai không nhún được, nên tay giơ cao thấp hơn người múa 4–6 cm.
- **Ngực nghiêng sang bên vẫn chỉ khoảng 60 % của người múa, như v9.** Người múa uốn được chữ S: thân nghiêng mà đầu vẫn ở giữa. Robot chỉ có một khớp nghiêng ở eo, nghiêng thêm thì đầu lệch chỗ. v10 chọn giữ đầu đúng chỗ. Rõ nhất ở bước 10, 17 và 20 (lệch 3–4°).
- Cú đập đầu (16,90 và 20,60 s): tay trái robot không với xa được như người múa, ngắn khoảng 6 cm. Ngón tay cao su cong lên nên hai bàn tay lệch nhau, không chồng khít.
- Ngón tay không nắm, không xòe được. Cú "chỉ một ngón" ở 52,6 s thành bàn tay mở.
- Đi tới trước ngắn hơn người múa (khoảng 0,7 m thay cho 1,7 m). Hai bước sang bên cũng ngắn hơn (0,57 m thay cho 0,71 m).
- Ở 51,2 s hai chân đi sát nhau, chỉ cách 25 mm.
- Mắt: robot không có cổ, nên chỗ người múa quay mặt hẳn sang bên thì robot chỉ quay ngực.

## 11. Câu hỏi cho bạn

1. Bước đi tới trước (50,3–52,4 s): giữ khoảng 0,7 m, hay để robot bước tại chỗ cho dễ giữ thăng bằng?
2. Hai cú nhấc gối ở phần kết (53,9 và 55,7 s) đứng một chân khoảng 0,6 giây, chân nhấc cao 26–28 cm. Giữ, hay hạ thấp cho dễ tập?
3. Bạn từng nói về "bước cười": bàn tay lướt ngang má trái, rồi má phải, rồi xuống. Trong bài này người múa không có động tác đó. Có phải bạn nói về bài kia không? Chỗ gần nhất ở đây là bàn tay đưa lên miệng lúc 17,57 và 21,37 s.
