# Hai Đóa Hoa Mùa Xuân: tinh túy nằm ở đâu, v20 còn thiếu gì, sửa thế nào

Trong bài này:
- **Thấy** = nhìn trên hình phóng to. **Đo** = tính từ khung xương, sau khi đã bỏ chuyển động của máy quay. **Đoán** = cách tôi hiểu, chưa có gì chứng minh.
- "Trái, phải" luôn là trái, phải của người múa và của robot (ngược với người xem).
- Số cm của cô ấy đã nhân 0,84 cho vừa cỡ robot. Chỗ nào để nguyên cỡ người thì có ghi "cỡ người".

Xem nhanh: video `out/skeleton/hai_doa_hoa_mua_xuan_v22_so_sanh.mp4` (cô ấy, v20, bản đề xuất; có chấm phách chạy bên dưới) và bốn tấm hình `out/phan_tich_v22/ket_qua_1.jpg` tới `ket_qua_4.jpg` (đường đỏ là trục thân: chân, hông, ngực, đầu).

## 1. Nói ngắn gọn

1. **v20 đúng hình bàn tay nhưng sai cái thân.** Cô ấy múa bằng hông: hông đi một bên thì ngực đi bên kia, đầu gần như đứng yên. Thân v20 đổ qua đổ lại một khối như con lắc đồng hồ, mỗi phách một lần, đều tăm tắp.
2. **Dứt khoát và dẻo không phải là hai loại động tác. Chúng nằm trong cùng một phách.** Trước phách: cổ tay đi trước, bàn tay rủ theo, cuộn lại (dẻo). Đúng phách: cẳng tay xoay, bàn tay bung ra trong khoảng 0,1 giây (dứt khoát). Rồi khép lại từ từ (dẻo). Tôi gọi là **cuộn – bung**. v20 gần như không có.
3. **Cô ấy thở bằng gối.** Ở giữa bài người bật lên đúng phách và chìm giữa phách; cuối mỗi câu chìm sâu rồi lặng. v20 làm ngược: thấp nhất đúng phách, và không bao giờ lặng.
4. v21 tệ hơn v20 vì đặt "dứt khoát" nhầm chỗ: bắt cả cánh tay phóng nhanh rồi đứng chờ. Cô ấy không làm vậy.

| | Cô ấy | v20 | v21 | Bản đề xuất |
|---|---|---|---|---|
| Hông đúng bên, trên 23 phách mà hông lệch rõ | 23 | 10 | 10 | **23** |
| Lên xuống khớp với cô ấy (1 = y hệt, 0 = không liên quan) | 1 | −0,10 | −0,10 | **0,88** |
| Đầu đi ngang (cm, cỡ người) | 6,8 | 23,0 | 23,0 | **6,4** |
| Cổ tay lệch so với cô ấy, trung bình (cm) | 0 | 7,7 | 7,9 | **2,9** |
| Lòng tay xoay khi bung đúng phách (bảy chỗ) | khoảng 90° (nhìn hình) | đa số 16–44° | đa số 14–53° | **64–125°** |
| Hai tay lúc giữ thế 7,46–7,68 s (m/s, càng nhỏ càng lặng) | 0,24 | 0,61 | 0,47 | **0,24** |
| Độ giật ở vai và khuỷu (rad/s³) | | 228 | 495 | 270 |
| Độ giật ở cổ tay (rad/s³) | | 438 | 722 | 545 |
| Thời gian điểm tựa rơi ra ngoài bàn chân (ước lượng) | | 35 % | 35 % | **0,4 %** |
| Bắp tay ép vào vỏ ngực ở thế kết (theo mô hình va chạm) | | 28 mm | 27 mm | **5 mm** |

Bản đề xuất mới là hình động tính trên máy. **Chưa thử với bộ giữ thăng bằng, chưa chạy robot thật.**

**Phần v20 làm đúng, nên giữ:** thứ tự các thế, ngực nghiêng đúng phía (khớp 0,94), giờ của phần lớn các đỉnh tay (lệch không quá 0,05 s), nét cười dọc hàm theo ý bạn, tay không nhảy giữa hai cách gập.

## 2. Tám chỗ mất tinh túy, xếp theo mức người xem nhận ra

**1. Hông, ngực, đầu không đối nhau (cả bài).** Đo: hông v20 ngược bên với cô ấy ở 13 trong 23 phách: 2,73; 3,15; 3,56; 3,98; 4,39; 6,04; 7,70; 8,11; 9,35; 9,77; 10,60; 11,84; 14,32 s. Vì hông đi cùng phía với ngực nên đầu v20 văng 23 cm, cô ấy chỉ 7 cm. Đây là lý do chính làm robot trông như "lắc" chứ không "múa".
*Sửa:* hông robot đi theo đúng điểm đổi bên của cô ấy, khoảng 5 cm mỗi bên; hông bị đẩy ra thì cao hơn 3–5°; ngực nghiêng ngược lại 5–11°.

**2. Không thở, không có dấu chấm câu.** Đo: vai cô ấy lên xuống 6,4 cm (cỡ người), v20 2,3 cm. Từ 5,6 tới 9,8 s cô ấy ở trên cao đúng phách, v20 ở dưới thấp đúng phách. Cô ấy có bốn chỗ chìm sâu: 4,6; 7,5–7,8; 11,3; và từ 14,1 s tới hết. v20 không có chỗ nào.
*Sửa:* chìm tối đa 4,4 cm, đỉnh rơi đúng phách.

**3. Bàn tay không "cuộn – bung", và lòng tay sai mặt ở khúc hoa nở.** Thấy: cô ấy bung lòng tay ra khán giả ở 4,05; 4,43; 4,83; 9,81; 10,60; 11,00; 11,45 s, mỗi lần 0,06–0,1 giây. Đo: v20 xoay 16–44° ở đa số các chỗ đó. Ở 10,2–11,6 s hai lòng tay v20 cứ mở sẵn ra trước nên giống "giơ tay đầu hàng". Ở 7,06–7,30 s lòng tay v20 quay vào mình, còn cô ấy quay ra khán giả.
*Sửa:* cuộn 0,2 giây rồi bung trong 0,10–0,23 giây, đúng phách.

**4. Tay xa mặt, xa tim, khuỷu bè ra.** Đo: thế xòe tay 7,5 s hai cổ tay v20 cách nhau 58 cm, cô ấy 37. Chụm trước tim: v20 cách 19–26 cm, cô ấy 3–4. Lời từ miệng 9,2 s: tay v20 thấp hơn 8–9 cm. Tay trái ở đỉnh hái hoa: v20 cao hơn 7–9 cm. Búp: khuỷu v20 ra ngoài 32 cm, cô ấy 25.
*Sửa:* kéo tay về đúng chỗ, trung bình dời 6–7 cm.

**5. Ngực và mặt quay sai hướng.** Đo ở v20: kẹt ở −30° suốt 2,3–3,5 s (cô ấy đã quay lại cười với khán giả từ 2,8 s); quay quá tay −42° ở 6,66 s nên mất mặt; không quay sang trái ở 5,7–6,1 s; và ngả ra sau 4–10° ở 5,3–7,1 s, đúng lúc cô ấy cúi nhìn tay.
*Sửa:* 2,3 s quay −30°, từ 2,8 s còn −14 tới −17°; 5,8–6,0 s quay +18°; 6,6–6,9 s chỉ −22°; cúi 5–6° thay vì ngả.

**6. Chỗ lặng không lặng.** Đo: ở 7,46–7,68 s tay v20 vẫn đi 0,61 m/s (cô ấy 0,24). Từ 9,9 tới 11,1 s hông cô ấy đứng yên 1,2 giây, chỉ bàn tay chơi; hông v20 lắc tiếp. Ở thế kết cô ấy đứng yên, v20 vẫn đổi bên.
*Sửa:* giữ thật ở 5,85–6,0; 6,66–6,84; 7,43–7,69; 9,89–10,11 và 14,1–14,95 s.

**7. Mất nhịp thở ở 3,7 s.** Thấy: cô ấy gom hai tay về ngực, cổ tay cong lên, bàn tay rủ xuống, mắt nhìn xuống, rồi mới nở ra. v20 làm ngược hẳn: tay phải *giơ lên* đỉnh ở 3,68 s, đúng lúc tay cô ấy xuống thấp nhất (3,65 s). Lệch 21 cm.
*Sửa:* chèn nhịp gom ở 3,69 s, rồi cổ tay lên trước, ngón theo sau.

**8. Vào sớm ở lần với đầu tiên.** Đo: v20 nhấc tay ở 1,80 s, cô ấy 2,02 (tay phải) và 2,10 (tay trái); tới đỉnh sớm 0,14 s. v20 còn nhấc tay sát người, cô ấy quét rộng từ dưới lên. Phần còn lại của bài v20 khớp trong khoảng 0,05 s; chỉ khúc 4 và khúc 8 trễ 0,05–0,10 s.
*Sửa:* xem mục 9.

**Nếu chỉ làm được ba việc thì theo thứ tự này:** thay hông và gối (điểm 1, 2); cho bàn tay cuộn – bung ở khúc 3, 6c, 6d (điểm 3); sửa hai thế 7,1 và 7,5 s (điểm 3, 4).

## 3. Vì sao v21 xem tệ hơn v20

v21 là v20 với đúng một thay đổi: thời gian đi trên cùng đường tay. Chỗ "dứt khoát" thì chờ, phóng nhanh, tới sớm rồi giữ. Đo tốc độ hai cổ tay cộng lại (trung bình / nhanh nhất, m/s; phần trăm = thời gian gần như đứng):

| Khúc | Cô ấy | v20 | v21 |
|---|---|---|---|
| 2 hái hoa, từ 2,35 s | 1,53 / 2,74; đứng 0 % | 1,55 / 2,33; 0 % | 1,56 / **3,51**; **15 %** |
| 4 nắm tay | 1,07 / 1,88; 2 % | 1,21 / 2,06; 6 % | 1,22 / **2,63**; **10 %** |
| 5b xòe tay (chỗ cần lặng) | 0,81 / 2,18; 27 % | 0,99 / 2,11; 7 % | **1,30** / 2,29; 13 % |
| Thế kết (chỗ cần lặng) | 0,09 / 0,15; 100 % | 0,16 / 0,32; 73 % | 0,19 / 0,31; 55 % |

- **Tay chết giữa câu.** Thấy: 2,50–2,77 s tay trái v21 đứng trên đỉnh trong khi tay cô ấy còn đang đi. Ở khúc hái hoa tay cô ấy *không bao giờ* dừng: lúc chậm nhất vẫn 0,7 m/s, v20 0,4, v21 chỉ 0,2.
- **Rồi phóng.** Các cú hái: cô ấy 2,0–2,7 m/s, v20 2,3–2,4, v21 3,5–3,6. Tay trái ở 8,3 s: v21 2,3, cô ấy và v20 1,7. Độ giật ở vai và khuỷu tăng gấp đôi (228 lên 495), nên mắt thấy giật chứ không thấy dứt khoát.
- **Tay đứng mà hông vẫn lắc.** Chân và hông của v21 y hệt v20, nên lúc tay chờ thì thân vẫn đung đưa bên dưới: tay và thân rời nhau.
- **Chỗ cần lặng lại không lặng** (hai dòng cuối của bảng).
- **Cổ tay trễ** được thêm vào các khúc "dẻo" không có trong số đo của cô ấy. Cái dẻo của cô ấy là bàn tay cuộn lại, không phải cả bàn tay đi chậm hơn.

**Bài học:** đừng tạo dứt khoát bằng cách đổi tốc độ cả cánh tay. Dứt khoát = bàn tay bung đúng phách + gối và hông bật đúng phách. Cánh tay thì luôn đi, chỉ lặng ở năm chỗ nêu ở điểm 6.

## 4. Luật chung của điệu múa này

- **Chữ S.** Hông đẩy sang một bên, ngực nghiêng về bên kia, đầu nghiêng ngược lại với ngực. Đo: đầu và ngực nghiêng ngược nhau (tương quan −0,77). Hông bị đẩy ra là hông cao hơn; trọng tâm nằm ở chân bên đó.
- **Hông đi trước.** Đo: ở đa số các lần đổi bên (2,9; 6,1; 7,8; 8,95; 9,5; 13,65 s) hông bắt đầu trước tay 0,05–0,2 s, vai theo sau hông khoảng 0,05 s. Có bốn chỗ tay hoặc khuỷu mở đường: 2,14; 5,34; 11,97; 12,83 s. Số này hơi nhiễu, tin hướng chứ đừng tin từng phần trăm giây.
- **Không phải mỗi phách một bên.** Đổi bên từng phách chỉ có ở 2,3–4,4 s. Từ 5,4 tới 9,6 s mỗi bên khoảng hai phách. Từ 9,9 tới 11,1 s đứng hẳn một bên. Chính cái *không đều* này làm nó sống; v20 đều như máy đếm nhịp.
- **Bàn tay vẽ vòng, không đi đi lại lại trên một đường.** Đo ở khúc hái hoa: đường lên và đường xuống của cô ấy cách nhau 4–9 cm, v20 không quá 1 cm. Bản đề xuất: tay phải 9 và 3 cm, tay trái 3 và 1 cm (vòng thứ hai của tay trái vẫn còn hẹp).
- **Cuộn – bung.** Cổ tay đi trước, ngón theo sau. Trước mỗi điểm nhấn bàn tay gập hoặc quay mu ra khán giả, đúng phách thì bung, ở lại khoảng 0,1 s, rồi khép êm.
- **Không cần tay to.** Từ 3,9 s trở đi hai tay hầu như luôn nằm trong khung từ bụng tới thái dương, khuỷu gần sườn. Chỗ rộng duy nhất là lần với cành hoa đầu tiên.

**Nhạc (đo từ tiếng trong video):** 145 phách mỗi phút, mỗi phách 0,4138 s, các phách rơi ở 2,32 + 0,4138 × k. Cứ hai phách có một phách mạnh: 6,45; 7,28; 8,10; 8,93; **9,76 (mạnh nhất cả bài)**; 10,59; 11,42; 12,25; 13,07 s. Sau lần với đầu tiên, tay cô ấy thường tới chỗ trước phách 0,03–0,17 s, còn cú bung bàn tay rơi đúng phách hoặc sau phách không quá 0,07 s.

## 5. Robot không có cổ thì lấy gì thay cái đầu

Đầu robot dính vào ngực, nên cái nghiêng đầu ngược với thân thì **không chép được**. Thay bằng:

| Cô ấy làm bằng đầu, mắt | Robot làm bằng | Con số |
|---|---|---|
| Đầu đứng yên trong khi hông đi | hông đẩy, hông nghiêng, eo nghiêng ngược | hông ±5 cm và ±5°, ngực tối đa 11°; đầu chỉ đi 6,4 cm (cỡ người) |
| Nhìn cành hoa | xoay ngực sang phải | −30° ở 2,3 s |
| Quay lại cười với khán giả | trả ngực về | còn −14 tới −17° từ 2,8 s |
| Cúi nhìn tay, e thẹn | eo cúi | +4 tới +6° ở 3,74; 5,6–5,9; 7,0; 12,9 s |
| Ngẩng cằm, tự hào | eo ngả nhẹ | −2 tới −4° ở 2,3; 7,5; 9,7–11,2; từ 13,4 s |
| Liếc qua vai trái, vai chạm cằm | ngực xoay phải và nghiêng phải để vai trái nhô lên | xoay −18 tới −22°, nghiêng 5–6°, ở 6,43–6,87 s |
| Đầu nghiêng làm duyên | ngực quay nhẹ −3 tới −6°, hai tay cao thấp lệch nhau | tay trái cao hơn 3–4 cm ở 4,0–4,8 và 13,0–13,5 s; khung ảnh 9,9 s cũng nghiêng |

Vì thiếu cái nghiêng đầu, tôi cho hông robot đi rộng hơn cô ấy khoảng 1–2 cm ở các thế chính.

## 6. Từng khúc

### Khúc 1. Chờ nhạc (0 – 1,95 s)
- **Ý (đoán):** yên lặng trước câu múa.
- **Thấy:** đứng cao, tay xuôi, hai bàn chân sát nhau, mũi chân hơi mở, mặt hướng khán giả. Đẹp vì *không làm gì cả*, nên cú với sau đó mới nổi.
- **Đo:** hông lệch trái 2–3 cm (chân trụ là chân trái), không lắc.
- **v20 thiếu:** đã lắc đều ±4,4 cm và tay nhấc từ 1,80 s.
- **Sửa:** đứng yên, cao; tay xuôi tới 2,02 s.

### Khúc 2. Hái hoa (1,95 – 3,64 s)
- **Ý (theo bạn):** với cành hoa ở góc cao, kéo chéo xuống. Hai lần với, hai lần hái.
- **Thấy, tay:** tay phải quét rộng từ dưới, lòng tay ngửa (2,10), lên góc cao, năm ngón xòe, mu tay ra khán giả (2,40). Các ngón gập vào lần lượt từ ngón út: **đó là lúc hái** (2,50–2,60). Hoa nắm hờ ở vai phải (2,70). Tay trái làm ngược pha: ở bụng, lòng tay ngửa (2,2–2,4), rồi lên đỉnh, xòe (2,68). Lặp lại: đỉnh phải 3,02, đỉnh trái 3,47.
- **Bắt đầu từ đâu:** lần với đầu thì tay mở đường, hông *ở lại* bên trái, nên từ hông trái tới tay phải thành một đường chéo dài. Lúc hái thì ngược lại: hông bắn sang phải trước tay khoảng 0,1 s, vai theo, tay sau cùng.
- **Chân trụ, gối:** trái, phải, trái, phải ở 2,2; 2,6; 3,2; 3,55. Cao nhất ở 2,30, rồi sụp 5 cm (cỡ người) trong 0,25 s: đó là cú "giật" hoa.
- **Ngực, mắt:** ngực xoay phải khoảng 20–30° (nhìn hình), nghiêng trái 11° lúc hái, nghiêng phải 5° lúc với lần hai. Mắt nhìn xuống hoa ở 2,1–2,7; từ 2,8 cười với khán giả như khoe hoa.
- **Dẻo hay dứt khoát:** tay không lúc nào dừng; cái gọn nằm ở hông, gối và ngón gập cùng lúc.
- **v20 thiếu:** vào sớm 0,21–0,28 s, đỉnh sớm 0,14 s; nhấc tay sát người (lệch 36 cm ở 2,00 s); tay trái cao hơn 7–9 cm; lên xuống trên một đường; hông ngược bên ở 2,73; 3,15; 3,56; ngực kẹt ở −30°.
- **Sửa thân:** 2,30 hông +2,6 cm, cao hết cỡ, ngực −30°. 2,61 hông −4,4 cm, chìm 3,2 cm, ngực nghiêng trái 10°. 3,08 hông +4,2 cm, chìm 3 cm. 3,54 hông −2,4 cm.
- **Sửa tay:** quét ra 0,36–0,375 m; đỉnh tay trái còn khoảng 0,13 m trên vai (v20 0,22); lên ở phía trong, xuống ở phía ngoài. Lòng tay trái ngửa ở bụng lúc 2,24–2,36 và 3,05, đúng ý bạn.

### Nhịp thở (3,64 – 3,86 s)
- **Ý (đoán):** ôm hoa vào lòng, lấy hơi để nở ra. Rất ngắn nhưng nối khúc 2 với khúc 3.
- **Thấy:** hai cổ tay cong lên ở ngực, bàn tay rủ xuống; mắt nhìn xuống. Rồi cổ tay lên trước, ngón theo sau.
- **Đo:** tay phải thấp nhất ở 3,65; người chìm 3,5 cm (cỡ người) ở 3,8 s; hông đi từ phải sang trái.
- **v20 thiếu:** cả nhịp này; tay phải giơ lên như chào.
- **Sửa:** 3,69 s tay phải [0.22, 0.165, −0.12], tay trái [0.25, −0.09, 0.01], ngón chúi xuống; 3,81 s hai cổ tay đã lên cạnh má, bàn tay trái còn rủ nên đi *dưới* mặt, không che mặt. Chìm 3,2 cm, cúi 5°.

### Khúc 3. Nắng xuân tỏa xuống (3,86 – 5,25 s)
- **Ý (đoán):** hai tay cạnh má như hai tia nắng, tỏa ra rồi chìm dần.
- **Thấy:** đây là chỗ **cuộn – bung** rõ nhất. Ngay trước phách là cạnh hoặc mu bàn tay, rồi bật ra lòng tay ở **4,05; 4,43; 4,83**, tới 5,0–5,13 thì xòe như cánh hoa, 5,27 úp xuống.
- **Bắt đầu từ đâu:** cẳng tay xoay; vai và khuỷu gần như không động. Khuỷu nằm sát sườn.
- **Chân trụ, gối:** trái 3,9; phải 4,4; giữa 4,8; trái 5,0–5,4, càng về sau càng chậm. Người chìm chậm tới thấp nhất ở 4,6 (5 cm cỡ người).
- **Ngực, mắt:** ngực gần thẳng; đầu nghiêng phải làm duyên tới 28° (4,3), nhắm mắt cười (4,6), ngẩng cằm (5,0).
- **Đo, tay:** tay trái cao hơn tay phải 5–7 cm lúc đầu, còn 3 cm ở 4,8; cả hai chìm từ cạnh má xuống bụng.
- **v20 thiếu:** lòng tay chỉ xoay 16–39° (chỉ một lần xoay nhiều là tay trái, nhưng ở 3,92 s, sớm); tay rộng hơn 3–5 cm mỗi bên; không chìm; hông ngược bên ở 3,98 và 4,39.
- **Sửa:** mỗi phách: khép tới đúng phách, bung sau 0,12 s, giữ 0,07 s, khép êm 0,18 s. Tay trái cao hơn 3–4 cm. Người chìm tới 3,8 cm ở 4,62.

### Khúc 4. Nắm tay đổi bên (5,25 – 6,90 s)
- **Ý (đoán):** e thẹn, giấu mặt rồi liếc ra.
- **Thấy:** 5,47 ngón trỏ phải chỉ vào mình; 5,53–5,60 nắm tay phải trước tim, ngón cái lên. **Thế A** (5,85–6,0): nắm tay trái ở cằm, cẳng tay phải nằm ngang dưới khuỷu trái, ngực xoay sang *trái*. 6,16 hai tay đổi chỗ. **Thế B** (6,3): tay phải trước vai phải, tay trái chếch xuống. **Thế C** (6,6–6,85): hai tay dồn sang bên phải, *vai trái nhô lên chạm cằm*.
- **Bắt đầu từ đâu:** ở 5,3 s tay mở đường; từ 6,1 s hông và ngực xoay trước, tay theo. Ngay trong thế giữ người vẫn nhổm lên theo phách nên không bị "đơ".
- **Chân trụ, gối:** phải ở 5,6–6,2, hơi sang trái từ 6,4. Nhún nhanh và nhỏ (2,5 cm cỡ người): cao đúng phách 5,6; 6,03; 6,42; 6,83, thấp giữa phách.
- **Ngực, mắt (nhìn hình):** xoay trái 15–20° ở 5,7–6,1; xoay phải 20–25° ở 6,4 và 30–35° ở 6,6–6,9. Mắt nhìn xuống nắm tay (5,2–5,9), ngước lên cười (6,0), cúi cằm (6,3), cười liếc qua vai (6,5–6,8).
- **v20 thiếu:** không xoay trái ở thế A (−6° thay vì khoảng +18°); ngả ra sau 4–10° thay vì cúi; xoay phải quá tay (−42°) nên mất mặt; tay trái ở thế A cao hơn 8 cm; tay trễ 0,05–0,09 s.
- **Sửa:** 5,81 hông −5,2 cm, ngực +18°, cúi 5°, tay trái [0.20, 0.12, −0.05]. 6,43 cao đúng phách, ngực −18° và nghiêng phải 5° cho vai trái nhô. 6,84 ngực −22°. Cô ấy xoay ngực nhiều hơn thế nhưng đầu vẫn quay lại khán giả; robot không quay đầu riêng được nên tôi dừng ở −22°.

### Khúc 5a. Hoa nở trước tim (6,90 – 7,35 s)
- **Ý (đoán):** gom hoa vào tim rồi cho hoa nở ngay tại đó.
- **Thấy:** tay trái rơi xuống trước, bàn tay rủ rồi duỗi phẳng (7,00); tay phải nắm hờ lên từ phía sau. 7,10–7,23: hai cổ tay bắt chéo, **cả hai lòng tay ra khán giả**, các ngón xòe sang hai bên như một bông hoa. 7,30 hai tay tách ra, ngón vẫn chỉ lên. Mắt nhìn thẳng khán giả.
- **Bắt đầu từ đâu:** gối chìm cùng lúc tay gom (7,0), rồi cả người bật lên cùng lúc hoa nở.
- **Chân trụ, gối:** ở giữa, hơi sang phải. Chìm 3 cm (cỡ người) ở 7,0, cao gần nhất cả bài ở 7,2.
- **Đo, tay:** hai cổ tay cách nhau 3–4 cm.
- **v20 thiếu:** lòng tay quay vào mình (ngược gần 170° ở 7,17); hai tay cách 19–26 cm; ngả ra sau 9° ở 7,07.
- **Sửa:** 7,17: tay trái trước [0.295, −0.01, −0.10], tay phải sau [0.17, 0.06, −0.115], lòng tay [0.97, 0.15, 0]. Robot giữ khoảng 8 cm giữa hai cổ tay cho đủ 30 mm hở. Người chìm 3 cm và cúi 5° ở 7,02, bật lên hết ở 7,20.

### Khúc 5b. Xòe tay như xòe tà áo (7,35 – 7,85 s)
- **Ý (đoán):** nhún chào, đưa hoa ra.
- **Thấy:** từ 7,30 tới 7,40 hai bàn tay lật từ "ra trước" sang "úp" rất nhanh, rồi **đứng yên 0,25 giây**. Lòng tay *úp*, cổ tay bẻ ngược, đầu ngón cong vểnh lên. Đầu ngã sang phải, cười; 7,8 nhắm mắt.
- **Chân trụ, gối:** phải; chìm sâu nhất giữa bài (5 cm cỡ người). Ngực nghiêng trái 12°, đầu nghiêng ngược lại 23°. Đây là chữ S mạnh nhất và là chỗ lặng đầu tiên.
- **Nhấn và thở:** nhấn ở chỗ *dừng*, không phải ở chỗ nhanh.
- **v20 thiếu:** hai tay cách nhau 58 cm (cô ấy 37), lòng tay lửng (lệch 72–78°), tay không dừng (0,61 m/s), không chìm, hông trôi sang trái.
- **Sửa:** tới chỗ ở 7,43, giữ tới 7,69; chìm 4,4 cm; hông −5 cm; ngực nghiêng trái 10,5°. Tay [0.22, 0.235, −0.19] và [0.262, 0.145, −0.185], ngón [0.42, 0.85, 0.33], lòng tay [0.33, 0.20, −0.92].

### Khúc 6a. Chỉ lên, chỉ vào má (7,85 – 8,92 s)
- **Ý (đoán):** "nhìn nụ cười này": chỉ trời, chỉ khóe miệng, rồi nở hai bên má.
- **Thấy:** tay phải rơi, lăn vào trong, rồi lên bằng cổ tay (7,73–7,9); ngón trỏ phải thẳng lên ở 8,13. Tay phải gập vào khóe miệng (8,2–8,5) trong khi ngón trái chỉ lên (8,4–8,5). Hai bàn tay gập phẳng dưới cằm (8,65), rồi các ngón đi lên hai má, mu tay ra khán giả (8,8–8,95).
- **Bắt đầu từ đâu:** hông và gối trước (7,8), cổ tay theo, ngón sau cùng.
- **Chân trụ, gối:** ở *nguyên* bên trái suốt 8,0–8,7 rồi mới bắn sang phải. Ba lần bật lên đúng phách: 8,08; 8,50; 8,92.
- **Ngực, đầu:** ngực gần thẳng, nghiêng phải 7° ở 8,5; đầu nghiêng trái 8°.
- **v20 thiếu:** lên xuống ngược phách ở cả ba chỗ; hông ngược bên ở 8,11.
- **Sửa:** cao hết cỡ ở 8,09; 8,51; 8,93; chìm 2,2–2,4 cm ở giữa; hông +4 tới +4,6 cm.

### Khúc 6b. Gửi lời từ miệng (8,92 – 9,60 s)
- **Ý (đoán):** lời yêu hay nụ hôn gửi đi từ môi.
- **Thấy:** 9,07–9,33 đầu ngón ở môi, **mu tay ra khán giả**, lòng tay về phía mặt mình. 9,40 hai bàn tay lật *ngửa* về phía khán giả: đó là lúc gửi. 9,50 ngón lên lại.
- **Bắt đầu từ đâu:** hông sang phải trước (8,95), ngực nghiêng theo, tay gần như đứng, cuối cùng chỉ bàn tay lật.
- **Chân trụ, gối:** phải; chìm nhẹ 9,15, nhổm nửa chừng 9,35. Ngực nghiêng trái 10–11°, đầu nghiêng ngược lại 19°.
- **v20 thiếu:** nghiêng tới 18° nên như sắp ngã; tay thấp hơn 8–9 cm, ở ngực chứ không ở miệng; hông trôi sang trái ở 9,35.
- **Sửa:** ngực nghiêng 9–10°; hông −5,4 cm; cổ tay ở [0.245, 0.14–0.175, −0.005]; 9,39 lật ngửa.

### Khúc 6c. Khung ảnh quanh mặt (9,60 – 10,22 s)
- **Ý (đoán):** "chụp cái mặt cười này đi".
- **Thấy:** lấy đà rất rõ: 9,60–9,73 cổ tay cong lên cổ, ngón rủ xuống, cằm ngẩng, mắt nhắm. Ở phách **mạnh nhất bài (9,76)** hai bàn tay bật thành chữ L, lòng tay ra khán giả (9,76 tới 9,85), giữ yên tới 10,10. Tay trái nghiêng vào khoảng 30°, nên cái khung nghiêng theo đầu.
- **Bắt đầu từ đâu:** người lên cao trước, cổ tay rơi, bàn tay bung sau cùng.
- **Chân trụ, gối:** cao gần nhất ở 9,70, rồi hông sang trái 5 cm (cỡ người) và *ở lại đó*. Ngực nghiêng phải 8°.
- **v20 thiếu:** đang ở điểm thấp đúng lúc nhạc mạnh nhất; hông ngược bên.
- **Sửa:** cao hết cỡ ở 9,73, ngẩng 2–4°; cổ tay rơi trước, bàn tay bung sau (9,77 tới 9,885), giữ tới 10,11.

### Khúc 6d. Bàn tay chơi, người đứng yên (10,22 – 11,80 s)
- **Ý (đoán):** khoe duyên, đếm nhịp bằng bàn tay.
- **Thấy:** ngón chỉ vào thái dương (phải, cao hơn) và má (trái), mu tay ra khán giả; rồi bật thành khung ở **10,60; 11,00; 11,45**, mỗi lần 0,06–0,1 giây, khép lại êm. Mặt kiêu, mắt lim dim.
- **Bắt đầu từ đâu:** chỉ cẳng tay và cổ tay. Khuỷu, vai, hông đứng yên, nên cú bung nhỏ mà vẫn rõ.
- **Chân trụ, gối:** đứng yên bên trái tới 11,1 rồi đi rất chậm sang phải (tới 11,9). Người chìm dần tới 4,5 cm (cỡ người) ở 11,2. Ngực nghiêng phải tới 12°.
- **v20 thiếu:** lòng tay mở sẵn nên cú bung chỉ còn 23–44° và rơi trước phách 0,05–0,15 s; hông vẫn lắc từng phách. Đây là chỗ v20 giống "giơ tay" nhất.
- **Sửa:** hông +4,8 cm giữ nguyên 9,95–10,95; ba cú bung 64–84° đúng phách.

### Khúc 7. Vẽ nụ cười (11,80 – 12,80 s)
- **Giữ nguyên đường tay của v20 vì đó là ý bạn:** dọc má trái, ngang dưới cằm, cổ tay nâng cao dọc má phải. Tay cô ấy ở đoạn cuối thấp hơn khoảng 13 cm; tôi không chép.
- **Bắt đầu từ đâu (đo):** cánh tay mở đường (11,97), hông theo sau.
- **Chân trụ, gối:** phải ở 11,9 rồi về giữa; lên cao đúng phách 12,25; chìm từ 12,45; rất ít lắc.
- **v20 thiếu:** hông vẫn lắc ±4,5 cm trong lúc tay vẽ, nên nét cười bị rung.
- **Sửa:** chỉ sửa thân: hông trong khoảng 0 tới +2 cm ở 12,24–12,66, ngực gần thẳng.

### Khúc 8a. Khép búp (12,80 – 13,55 s)
- **Ý (đoán):** nụ hoa còn khép.
- **Thấy:** hai tay phẳng dưới cằm (13,0), rồi **cổ tay lên trước, bàn tay treo bên dưới** (13,1–13,45), khuỷu ngang vai, tay trái cao hơn 5–7 cm. Mắt nhắm nhìn xuống (12,9–13,1), rồi mở ra nhìn khán giả.
- **Bắt đầu từ đâu:** tay và khuỷu trước (12,83), rồi cả người lớn dần lên theo.
- **Chân trụ, gối:** giữa rồi sang trái 4 cm (cỡ người); cao nhất 13,4.
- **v20 thiếu:** không cúi nhìn; khuỷu bè; hai tay cao bằng nhau; trễ 0,1 s.
- **Sửa:** 12,88 cúi 5°; 13,41 cao hết cỡ, ngả 3°; cổ tay phải [0.17, 0.26, 0.135], trái [0.17, 0.255, 0.165], ngón chúi xuống 15–34°. Khuỷu chỉ thu được từ 32 còn 29 cm vì tay robot dài.

### Khúc 8b. Nở, ôm mặt (13,55 – 14,10 s)
- **Ý (đoán):** hoa nở, gương mặt là nhụy.
- **Thấy:** cẳng tay xoay, các ngón lên trước (13,6), rồi ngã ra ngoài trong lúc hai cổ tay chụm lại (13,7–13,9); lòng tay ngửa. Cằm ngẩng (13,75) rồi đầu ngã sang phải (14,0).
- **Bắt đầu từ đâu:** hông đi sang phải trước tay khoảng 0,05–0,2 s.
- **Chân trụ, gối:** từ trái sang phải; người còn cao tới 13,9 rồi mới chìm.
- **v20 thiếu:** không ngẩng; hai bàn tay dốc không đều (phải 56°, trái 40°).
- **Sửa:** hai tay cùng một góc như chữ V; ngẩng 3–4°.

### Kết (từ 14,10 s)
- **Thấy:** đứng yên hẳn, cười to. Đây là dấu chấm hết của bài.
- **Đo:** chân trụ phải, hông lệch 4 cm, chìm 5 cm (cỡ người), ngực nghiêng trái 12°, đầu nghiêng ngược lại 20–30°; tay chỉ còn 0,1 m/s.
- **v20 thiếu:** hông lắc tiếp sang trái, không chìm. Thêm một chỗ kỹ thuật: hai bắp tay v20 (và v21) ép vào vỏ ngực tới 28 mm trong mô hình va chạm từ 13,8 tới 15,7 s, nên robot thật khó giữ đúng thế này.
- **Sửa:** khóa hết từ 14,13 tới 14,95; khuỷu đưa ra trước và ra ngoài vài cm, chỗ ép chỉ còn 5 mm. Sau đó mới là đoạn kết của mình: lên từ từ một hơi tới 16,8 s.

## 7. Từng phách

Dấu + là bên trái của cô ấy, − là bên phải. Cột "cao" tính từ lúc đứng cao nhất. **Đậm** = hông v20 ngược bên với cô ấy.

| Phách (s) | Cô ấy làm gì | Hông: cô / v20 / mới (cm) | Cao: cô / v20 / mới (cm) | Nghiêng: cô / v20 / mới (°) | v20 thiếu gì |
|---|---|---|---|---|---|
| 1,91 | Đứng yên, tay còn xuôi, hơi dồn sang chân trái | +1,9 / +3,4 / +2,0 | +0,2 / −1,5 / −0,5 | 0 / +1 / 0 | hai tay đã nhấc từ 1,80 s |
| 2,32 | Với cành hoa: người cao nhất, tay phải lên góc cao, hông ở lại bên trái nên thân thành một đường chéo dài | +0,4 / −4,4 / +2,4 | +0,2 / −1,4 / +0,4 | +3 / +6 / 0 | tay lên đỉnh sớm 0,14 s; hông chạy sang phải theo tay nên mất đường kéo dài; đang ở điểm thấp |
| 2,73 | Nhát hái 1: hông bắn sang phải, ngực nghiêng trái, bông hoa nắm ở vai phải, tay trái ở đỉnh | −3,4 / **+4,4** / −3,5 | −1,5 / −1,5 / −1,3 | +9 / +11 / +7 | hông ở bên trái, cả người đổ một khối; tay trái cao hơn 8 cm |
| 3,15 | Với lần 2 vừa xong: hông trái, ngực nghiêng phải, tay phải bắt đầu kéo xuống | +3,3 / **−4,4** / +3,7 | −2,8 / −1,2 / −2,0 | −6 / −2 / −4 | hông ở bên phải |
| 3,56 | Nhát hái 2: hông phải, tay trái ở đỉnh | −2,4 / **+4,4** / −2,1 | −2,2 / −1,5 / −1,2 | +6 / +9 / +5 | hông ở bên trái |
| 3,98 | Vừa thở xong (3,7 s), hai tay vào cạnh má rồi BUNG lòng tay (4,05 s) | +1,8 / **−4,3** / +3,0 | −2,6 / −1,5 / −1,7 | −2 / −1 / −2 | không có nhịp thở; lòng tay phải chỉ xoay 23°; hông ngược bên |
| 4,39 | Bung lần 2 (4,43 s); hông phải, đầu nghiêng làm duyên | −2,2 / **+4,5** / −3,1 | −4,0 / −1,9 / −2,5 | +9 / +8 / +7 | bung 37°; hông ngược bên |
| 4,80 | Bung lần 3 (4,83 s), hai tay đã xuống ngực; gần điểm thấp nhất của câu | +0,1 / −4,4 / −0,2 | −4,3 / −1,9 / −3,5 | +3 / +1 / +2 | bung 16°; không chìm |
| 5,22 | Cánh hoa rơi: hai bàn tay úp xuống bên hông, mắt nhìn xuống | +2,2 / +4,4 / +3,4 | −2,7 / −1,9 / −2,4 | −4 / −2 / −5 | bàn tay đã khép lại từ 5,0 s, không có "cánh hoa" |
| 5,63 | BẬT LÊN, nắm tay phải trước tim, cúi nhìn nó | −2,5 / −4,4 / −2,6 | −1,1 / −1,9 / −0,7 | +1 / 0 / +3 | đang ở điểm thấp; ngả ra sau 6° thay vì cúi |
| 6,04 | Thế A: nắm tay trái ở cằm, ngực xoay sang trái; nhổm lên trong lúc giữ | −2,1 / **+4,4** / −3,6 | −0,9 / −1,8 / −0,7 | 0 / +4 / +3 | ngực xoay sang phải 7°; hông ngược bên |
| 6,46 | Đổi bên: xoay phải, vai trái bắt đầu nhô lên cằm | 0,0 / −4,5 / +1,8 | −0,9 / −2,0 / −0,4 | −2 / −3 / −5 | xoay quá nhanh, quá nhiều (30° rồi 42°) |
| 6,87 | Thế C: hai tay một bên, liếc khán giả qua vai trái | +0,2 / +4,5 / +1,7 | −1,0 / −2,1 / −0,7 | 0 / +5 / −6 | ngả ra sau 10°, mặt quay đi |
| 7,29 | Hoa nở trước tim: hai lòng tay RA KHÁN GIẢ, rồi tách ra | −1,5 / −4,5 / −2,0 | −0,9 / −2,0 / −0,9 | +6 / +6 / +4 | lòng tay quay vào mình; hông lệch hẳn sang phải |
| 7,70 | Hết chỗ lặng: tay xòe thấp, chìm sâu nhất, nghiêng 12° | −2,9 / **+4,5** / −4,9 | −4,5 / −2,3 / −4,8 | +12 / +10 / +11 | không chìm; hông ngược bên; tay đã rơi từ trước |
| 8,11 | BẬT LÊN: ngón tay phải chỉ trời | +1,9 / **−4,5** / +2,0 | −0,4 / −1,8 / −0,2 | −1 / −3 / −2 | đang ở điểm thấp; hông ngược bên |
| 8,53 | Ngón trái chỉ trời, tay phải ở khóe miệng; hông ở nguyên bên trái | +2,2 / +4,5 / +4,5 | −1,8 / −1,9 / −0,5 | −7 / −3 / −6 | lên xuống ngược phách |
| 8,94 | BẬT LÊN: các ngón mở cạnh hai má, hông bắn sang phải | −3,0 / −4,5 / −3,0 | 0,0 / −1,9 / −0,1 | +4 / +5 / +4 | đang ở điểm thấp |
| 9,35 | Lời từ miệng: hai bàn tay lật ngửa gửi đi (9,40 s) | −3,7 / **+4,5** / −5,0 | −1,8 / −2,8 / −1,5 | +10 / +17 / +9 | nghiêng 17° (cô 10°); tay thấp hơn 8–9 cm; hông ngược bên |
| 9,77 | PHÁCH MẠNH NHẤT: cao, ngẩng cằm, hai tay bung thành khung ảnh (9,81 s) | +1,3 / **−4,5** / +1,9 | −0,5 / −1,9 / −0,1 | −2 / −4 / −2 | đang ở điểm thấp; hông ngược bên |
| 10,18 | Giữ khung; hông ĐỨNG YÊN bên trái | +2,9 / +4,5 / +4,8 | −2,0 / −2,1 / −1,9 | −8 / −9 / −8 | hông vẫn đang lắc |
| 10,60 | Bung 1 từ thế chỉ vào thái dương | +3,1 / **−4,5** / +4,8 | −2,5 / −2,2 / −2,3 | −10 / −10 / −9 | lòng tay mở sẵn từ 10,45 s; hông ngược bên |
| 11,01 | Bung 2, chìm dần | +3,1 / +4,5 / +4,5 | −4,1 / −2,2 / −3,4 | −10 / −10 / −9 | bung 23–29°, sớm 0,05 s |
| 11,42 | Bung 3, trọng tâm bắt đầu đi sang phải | −1,2 / −4,5 / −0,4 | −3,9 / −1,9 / −3,5 | +1 / +2 / +1 | bung 30°, sớm 0,1 s; hông đã ở hẳn bên phải |
| 11,84 | Đã sang chân phải, tay chuẩn bị vẽ | −4,3 / **+4,5** / −4,9 | −2,8 / −2,1 / −3,0 | +9 / +7 / +8 | hông ngược bên |
| 12,25 | Vào má trái, điểm đầu của nụ cười; người lên cao | 0,0 / −4,5 / +0,7 | −1,5 / −1,6 / −0,3 | −2 / −3 / −2 | tay đúng; hông lệch phải |
| 12,67 | Má phải, cuối nụ cười; người thấp | −0,7 / +4,5 / 0,0 | −3,2 / −1,4 / −2,1 | +3 / +2 / +3 | tay đúng; hông lệch trái |
| 13,08 | Búp: cổ tay lên trước, bàn tay rủ theo | +0,6 / −4,5 / +1,3 | −2,9 / −1,9 / −1,6 | −1 / −3 / −1 | không có lúc cúi nhìn tay (12,9 s); hông lệch phải |
| 13,49 | Búp khép xong, hông trái, sắp mở | +2,0 / +4,5 / +3,2 | −1,6 / −1,6 / +0,1 | −4 / −3 / −4 | khuỷu bè ra như khung thành, hai tay cao bằng nhau |
| 13,91 | Hoa nở: hai cổ tay chụm, ngã nhẹ về hông phải | −2,0 / −4,5 / −2,4 | −1,7 / −1,9 / −1,3 | +8 / +9 / +5 | không ngẩng cằm; hai bàn tay dốc không đều (56° và 40°) |
| 14,32 | Kết: đứng yên hẳn, chìm, nghiêng 12° | −3,7 / **+4,5** / −5,0 | −5,1 / −2,0 / −4,4 | +12 / +11 / +11 | hông đã lắc sang trái; không chìm |

## 8. Sửa tay (dạng `touch_up.py`)

Đầy đủ 94 mốc, mỗi mốc có lý do: `out/phan_tich_v22/arms.yaml` (chạy thẳng được). Dưới đây là các mốc đổi nhiều: dời từ 9 cm trở lên, hoặc xoay từ 60° trở lên. P = tay phải, T = tay trái. Mỗi bộ số là [ra trước, ra ngoài về phía của nó, lên], vị trí tính bằng mét từ giữa hai vai.

| Giây | Tay | Vị trí v20 → mới | Ngón mới | Lòng bàn tay mới | Lòng tay xoay so với v20 |
|---|---|---|---|---|---|
| 2.00 | P | [0.17, 0.22, 0.03] → [0.11, 0.21, -0.32] (36 cm) | [0.35, 0.10, -0.90] | [-0.20, -0.95, 0.00] | 40° |
| 2.00 | T | [0.18, 0.03, -0.16] → [0.12, 0.17, -0.32] (22 cm) | [0.35, -0.05, -0.90] | [-0.10, -0.95, 0.00] | 66° |
| 2.13 | P | [0.11, 0.31, 0.19] → [0.12, 0.36, -0.18] (38 cm) | [0.20, 0.95, -0.10] | [0.45, 0.00, 0.90] | 90° |
| 2.13 | T | [0.18, -0.01, -0.14] → [0.19, 0.04, -0.27] (14 cm) | [0.40, -0.75, -0.45] | [-0.60, -0.20, 0.70] | 45° |
| 2.24 | P | [0.08, 0.33, 0.23] → [0.10, 0.38, 0.08] (16 cm) | [0.15, 0.75, 0.65] | [-0.60, -0.40, 0.60] | 43° |
| 2.36 | P | [0.11, 0.31, 0.18] → [0.07, 0.35, 0.26] (9 cm) | [0.15, 0.60, 0.80] | [-0.90, -0.20, 0.30] | 11° |
| 2.36 | T | [0.21, -0.01, -0.05] → [0.20, -0.09, -0.18] (15 cm) | [0.45, -0.88, 0.05] | [-0.10, -0.05, 1.00] | 29° |
| 2.51 | P | [0.16, 0.24, 0.05] → [0.12, 0.30, 0.13] (11 cm) | [0.20, -0.10, 0.97] | [-0.85, -0.50, 0.12] | 21° |
| 2.51 | T | [0.23, -0.05, 0.12] → [0.24, -0.10, -0.01] (13 cm) | [0.25, -0.50, 0.80] | [-0.85, 0.20, 0.40] | 11° |
| 2.80 | T | [0.23, -0.05, 0.13] → [0.23, -0.18, 0.07] (14 cm) | [0.20, -0.45, 0.87] | [-0.90, -0.30, 0.05] | 16° |
| 2.91 | T | [0.22, -0.02, -0.01] → [0.22, -0.17, -0.09] (17 cm) | [0.30, -0.65, 0.70] | [-0.60, 0.35, 0.60] | 6° |
| 3.05 | T | [0.18, 0.00, -0.12] → [0.20, -0.10, -0.18] (12 cm) | [0.45, -0.88, 0.05] | [-0.10, -0.05, 1.00] | 4° |
| 3.56 | P | [0.16, 0.23, 0.02] → [0.17, 0.25, -0.12] (14 cm) | [0.45, -0.42, 0.75] | [-0.58, -0.76, -0.15] | 21° |
| 3.56 | T | [0.23, -0.06, 0.16] → [0.23, -0.18, 0.12] (13 cm) | [0.18, -0.55, 0.80] | [-0.80, -0.58, -0.05] | 33° |
| 3.60 | P | [0.17, 0.23, 0.05] → [0.20, 0.23, -0.15] (20 cm) | [0.60, -0.50, 0.45] | [-0.40, -0.75, -0.45] | 32° |
| 3.60 | T | [0.24, -0.06, 0.12] → [0.24, -0.17, 0.07] (13 cm) | [0.25, -0.85, 0.45] | [-0.70, -0.50, -0.45] | 43° |
| 3.69 | P | [0.17, 0.26, 0.07] → [0.22, 0.17, -0.12] (22 cm) | [0.55, -0.30, -0.78] | [-0.70, -0.35, -0.36] | 41° |
| 3.69 | T | [0.25, 0.00, 0.03] → [0.25, -0.09, 0.01] (9 cm) | [0.32, -0.52, -0.79] | [-0.80, 0.18, -0.44] | 29° |
| 3.81 | P | [0.19, 0.29, 0.04] → [0.20, 0.20, 0.01] (10 cm) | [0.25, 0.00, 1.00] | [-0.10, -1.00, 0.00] | 35° |
| 3.90 | T | [0.22, 0.23, 0.04] → [0.21, 0.14, 0.07] (10 cm) | [0.22, -0.30, 0.93] | [-0.50, -0.85, -0.12] | 44° |
| 3.98 | T | [0.20, 0.26, 0.07] → [0.20, 0.17, 0.07] (10 cm) | [0.15, 0.00, 1.00] | [-0.10, -1.00, 0.05] | 27° |
| 5.81 | T | [0.19, 0.19, 0.02] → [0.20, 0.12, -0.05] (10 cm) | [0.10, -0.20, 0.97] | [-0.10, -0.98, -0.20] | 24° |
| 5.99 | T | [0.17, 0.17, 0.05] → [0.20, 0.12, -0.06] (12 cm) | [0.10, -0.20, 0.97] | [-0.10, -0.98, -0.20] | 33° |
| 6.16 | T | [0.26, 0.17, -0.08] → [0.26, 0.11, -0.18] (12 cm) | [0.60, -0.60, -0.15] | [-0.50, -0.60, -0.50] | 24° |
| 6.97 | T | [0.27, 0.03, -0.13] → [0.28, -0.08, -0.10] (12 cm) | [0.45, -0.88, -0.15] | [-0.35, -0.05, -0.93] | 91° |
| 7.06 | P | [0.22, 0.16, -0.09] → [0.17, 0.12, -0.16] (9 cm) | [0.45, -0.35, 0.80] | [0.55, -0.60, -0.57] | 105° |
| 7.06 | T | [0.28, 0.08, -0.14] → [0.29, -0.04, -0.10] (13 cm) | [0.25, -0.95, 0.10] | [0.10, 0.05, -1.00] | 144° |
| 7.17 | P | [0.21, 0.10, -0.07] → [0.17, 0.06, -0.12] (7 cm) | [0.10, -0.60, 0.80] | [0.97, 0.15, 0.00] | 169° |
| 7.17 | T | [0.28, 0.09, -0.11] → [0.29, -0.01, -0.10] (10 cm) | [0.10, -0.68, 0.73] | [0.97, 0.15, 0.00] | 168° |
| 7.22 | P | [0.22, 0.10, -0.07] → [0.17, 0.07, -0.12] (8 cm) | [0.10, -0.55, 0.83] | [0.97, 0.15, 0.00] | 158° |
| 7.22 | T | [0.28, 0.11, -0.10] → [0.29, 0.00, -0.10] (11 cm) | [0.10, -0.60, 0.79] | [0.97, 0.15, 0.00] | 158° |
| 7.30 | P | [0.25, 0.16, -0.11] → [0.23, 0.14, -0.15] (5 cm) | [0.15, 0.05, 0.99] | [0.97, 0.10, -0.16] | 99° |
| 7.30 | T | [0.27, 0.16, -0.13] → [0.26, 0.07, -0.14] (10 cm) | [0.15, 0.00, 0.99] | [0.97, 0.10, -0.15] | 106° |
| 7.43 | T | [0.25, 0.28, -0.20] → [0.26, 0.14, -0.18] (13 cm) | [0.42, 0.85, 0.33] | [0.33, 0.20, -0.92] | 42° |
| 7.52 | P | [0.21, 0.30, -0.17] → [0.22, 0.23, -0.19] (6 cm) | [0.42, 0.85, 0.33] | [0.33, 0.20, -0.92] | 74° |
| 7.52 | T | [0.23, 0.29, -0.19] → [0.26, 0.14, -0.18] (15 cm) | [0.42, 0.85, 0.33] | [0.33, 0.20, -0.92] | 72° |
| 7.60 | P | [0.21, 0.30, -0.18] → [0.22, 0.23, -0.19] (7 cm) | [0.42, 0.85, 0.33] | [0.33, 0.20, -0.92] | 78° |
| 7.60 | T | [0.22, 0.28, -0.19] → [0.26, 0.14, -0.18] (14 cm) | [0.42, 0.85, 0.33] | [0.33, 0.20, -0.92] | 77° |
| 7.69 | T | [0.19, 0.23, -0.25] → [0.26, 0.14, -0.18] (13 cm) | [0.42, 0.85, 0.33] | [0.33, 0.20, -0.92] | 47° |
| 7.82 | P | [0.21, 0.32, -0.14] → [0.21, 0.24, -0.10] (9 cm) | [0.45, 0.50, -0.74] | [-0.10, -0.80, -0.60] | 46° |
| 9.24 | P | [0.28, 0.14, -0.09] → [0.24, 0.17, -0.01] (10 cm) | [0.22, -0.62, 0.75] | [-0.88, 0.18, 0.41] | 27° |
| 9.24 | T | [0.29, 0.14, -0.09] → [0.24, 0.14, -0.01] (10 cm) | [0.22, -0.62, 0.75] | [-0.88, 0.18, 0.41] | 26° |
| 9.39 | P | [0.28, 0.14, -0.12] → [0.26, 0.17, -0.04] (9 cm) | [0.72, -0.60, 0.34] | [-0.25, 0.24, 0.94] | 14° |
| 9.39 | T | [0.30, 0.13, -0.12] → [0.26, 0.14, -0.03] (10 cm) | [0.72, -0.60, 0.34] | [-0.25, 0.24, 0.94] | 13° |
| 9.52 | T | [0.28, 0.19, -0.06] → [0.23, 0.13, 0.01] (10 cm) | [0.25, -0.35, 0.90] | [-0.85, -0.50, 0.05] | 19° |
| 9.62 | T | [0.24, 0.20, -0.03] → [0.21, 0.17, 0.06] (10 cm) | [0.25, -0.85, 0.45] | [-0.35, -0.52, -0.78] | 13° |
| 9.71 | T | [0.21, 0.20, 0.00] → [0.20, 0.17, 0.09] (9 cm) | [0.20, -0.95, -0.22] | [-0.05, 0.22, -0.97] | 22° |
| 10.54 | P | [0.18, 0.26, 0.02] → [0.18, 0.20, 0.06] (7 cm) | [0.12, -0.62, 0.77] | [-0.10, -0.77, -0.63] | 79° |
| 10.54 | T | [0.17, 0.27, 0.03] → [0.18, 0.18, 0.03] (8 cm) | [0.12, -0.62, 0.77] | [-0.10, -0.77, -0.63] | 79° |
| 10.70 | P | [0.15, 0.28, 0.02] → [0.18, 0.20, 0.07] (9 cm) | [0.05, -0.10, 0.99] | [1.00, -0.05, -0.05] | 37° |
| 10.70 | T | [0.15, 0.28, 0.04] → [0.19, 0.19, 0.01] (10 cm) | [0.05, -0.20, 0.98] | [1.00, -0.05, -0.05] | 33° |
| 10.93 | P | [0.17, 0.27, 0.01] → [0.17, 0.23, 0.09] (9 cm) | [0.12, -0.62, 0.77] | [-0.10, -0.77, -0.63] | 62° |
| 11.36 | P | [0.19, 0.27, 0.00] → [0.19, 0.27, 0.04] (4 cm) | [0.12, -0.62, 0.77] | [-0.10, -0.77, -0.63] | 62° |
| 11.36 | T | [0.20, 0.27, 0.00] → [0.19, 0.22, -0.01] (6 cm) | [0.12, -0.62, 0.77] | [-0.10, -0.77, -0.63] | 69° |
| 12.99 | P | [0.20, 0.23, -0.04] → [0.20, 0.19, 0.05] (10 cm) | [0.30, -0.93, -0.15] | [0.00, 0.16, -0.99] | 7° |
| 12.99 | T | [0.21, 0.21, -0.03] → [0.20, 0.18, 0.08] (11 cm) | [0.28, -0.88, -0.35] | [-0.05, 0.37, -0.93] | 16° |
| 13.16 | T | [0.16, 0.26, 0.05] → [0.18, 0.21, 0.14] (10 cm) | [0.22, -0.80, -0.55] | [-0.15, 0.53, -0.83] | 15° |
| 13.58 | P | [0.16, 0.28, 0.14] → [0.20, 0.20, 0.08] (11 cm) | [0.50, -0.30, 0.81] | [-0.10, -0.93, -0.28] | 31° |
| 13.71 | T | [0.20, 0.19, 0.06] → [0.21, 0.10, 0.06] (9 cm) | [0.30, 0.38, 0.88] | [-0.25, -0.85, 0.45] | 36° |

Nếu thấy các cú bung gắt quá, có thể bớt khoảng một phần ba: ở khúc 3 đổi lòng tay lúc khép từ [−0.10, −1.0, 0.05] thành [0.35, −0.94, 0]; ở khúc 6d đổi từ [−0.10, −0.77, −0.63] thành [0.30, −0.70, −0.60].

## 9. Sửa nhịp

| Chỗ | v20 (s) | Mới (s) | Dời | Cô ấy (s) |
|---|---|---|---|---|
| Nhấc tay phải lần đầu | 1,81 | 2,02 | +0,21 | 2,02 |
| Nhấc tay trái lần đầu | 1,80 | 2,08 | +0,28 | 2,10 |
| Đỉnh đầu tiên của tay phải | 2,24 | 2,38 | +0,14 | 2,39 |
| Các đỉnh còn lại của khúc 2 | 2,67; 3,07; 3,47 | 2,68; 3,06; 3,46 | 0 | 2,68; 3,02; 3,47 |
| Nhịp thở, chỗ thấp nhất | không có | 3,67 | chèn mới | 3,65 |
| Bung lòng tay khúc 3 | 4,03; 4,42; 4,82 | 4,00; 4,43; 4,83 | 0, nhưng xoay nhiều gấp 2–4 lần | 4,05; 4,43; 4,83 |
| Tay phải trước tim | 5,57 | 5,52 | −0,05 | 5,53 |
| Tay trái ở cằm (thế A) | 5,95 | 5,86 | −0,09 | 5,86 |
| Tay trái thấp nhất trước thế C | 6,42 | 6,35 | −0,07 | 6,36 |
| Xòe tay thấp | tới 7,48, không giữ | tới 7,46, giữ tới 7,69 | 0 | 7,44–7,69 |
| Bung lòng tay khúc 6d | 10,45; 10,95; 11,35 | 10,58; 10,99; 11,42 | +0,13; +0,04; +0,07 | 10,60; 11,00; 11,45 |
| Vẽ nụ cười | 11,9–12,7 | như cũ | 0 | 11,9–12,7 |
| Đỉnh của búp | 13,48 | 13,38 | −0,10 | 13,40 |
| Hông đổi bên | mỗi phách một lần | theo điểm đổi bên của cô ấy | | xem mục 7 |
| Người cao nhất, đoạn 5,6–9,8 | giữa phách | đúng phách | nửa phách (0,2 s) | đúng phách |
| Hông so với tay khi đổi bên | cùng lúc | hông trước 0,05–0,2 s | | trước 0,05–0,2 s |

## 10. Sửa thân

Đầy đủ 55 mốc, mỗi mốc có lý do: `out/phan_tich_v22/body.yaml`. Mỗi mốc gồm: hông sang bên (m, + là trái), chìm (m), nghiêng hông và xoay hông (độ), rồi ba khớp eo: xoay, nghiêng, cúi (độ). Dấu đã kiểm bằng cách dựng hình từng tư thế: `out/phan_tich_v22/signs.jpg`. Cần nhớ: khớp nghiêng eo dấu **+** là ngực ngã sang **phải**.

Các thế chính:

| Giây | Hông | Chìm | Ngực nghiêng | Ngực xoay | Cúi / ngẩng | Để làm gì |
|---|---|---|---|---|---|---|
| 2,30 | trái 2,6 cm | 0 | gần thẳng | phải 30° | ngẩng 3° | đường chéo dài tới cành hoa |
| 2,61 | phải 4,4 | 3,2 cm | trái 10° | phải 24° | cúi 3° | nhát hái |
| 3,74 | giữa | 3,2 | thẳng | phải 6° | cúi 5° | nhịp thở |
| 4,62 | phải 2,6 | 3,8 | trái 6° | phải 3° | cúi 1° | đáy của cú chìm chậm |
| 5,81 | phải 5,2 | 2,6 | trái 4° | trái 18° | cúi 5° | thế A, e thẹn |
| 6,84 | trái 2,0 | 0,3 | phải 6° | phải 22° | cúi 1° | thế C, liếc qua vai |
| 7,50–7,78 | phải 5,0 | 4,4 | trái 10,5° | phải 5° | ngẩng 2° | chữ S mạnh nhất, lặng |
| 8,09; 8,51; 8,93 | trái, trái, phải | 0 | | | | bật lên đúng phách |
| 9,16 | phải 5,4 | 2,8 | trái 10° | phải 6° | cúi 1° | lời từ miệng |
| 9,73 | trái 1,2 | 0 | thẳng | thẳng | ngẩng 2° | phách mạnh nhất, cao nhất |
| 9,95–10,95 | trái 4,8 | 1,6 tới 3,0 | phải 7–9,5° | thẳng | ngẩng 4° | đứng yên cho bàn tay chơi |
| 13,41 | trái 4,0 | 0 | phải 5° | thẳng | ngẩng 3° | búp vươn lên |
| 14,13–14,95 | phải 5,0 | 4,2 | trái 10,5° | phải 6° | ngẩng 4° | kết, đứng yên hẳn |

## 11. Đã kiểm và chưa kiểm

Đã kiểm trên bản đề xuất (`out/skeleton/huongly_g1_v22.npz`, 60 hình mỗi giây):
- Hai bàn tay cách nhau và cách thân ít nhất 32 mm. Không có lần nào tay nhảy sang cách gập khác. Không lúc nào che quá 30 % mặt.
- Bàn chân đứng yên, gối gập 28–57°, hông dời tối đa 5,4 cm, chìm tối đa 4,4 cm.
- Trọng tâm luôn nằm trên hai bàn chân. Điểm tựa ước lượng ra khỏi mép chân 0,4 % thời gian, gần như chạm mép.
- Vai và khuỷu giật hơn v20 một chút (270 so với 228), cổ tay giật hơn (545 so với 438). Cổ tay là cố ý, vì cú bung nằm ở đó.
- Bắp tay trái còn chạm nhẹ vỏ ngực trong mô hình va chạm ở 3,55 s (10 mm, 0,2 giây) và 6,8 s (7 mm, 0,3 giây).

Chưa kiểm: bộ giữ thăng bằng, sàn thật, robot thật. Muốn robot tự đứng múa thì phải huấn luyện lại theo chuyển động này.

Cách dựng lại (khoảng 3 phút, không dùng GPU). `touch_up.py` chỉ sửa được tay và eo nên phần hông, chân cần thêm `whole_body.py`:

```
cd scripts
python whole_body.py huongly_g1_v20 --body hai_doa_hoa_mua_xuan_v22_than.yaml --arms hai_doa_hoa_mua_xuan_v22_tay.yaml --name huongly_g1_v22
```

## 12. Điều tôi chưa chắc

- **Ý nghĩa từng khúc** là tôi đoán từ hình. Tôi không có lời bài hát. Chỉ khúc 2 và khúc 7 là theo lời bạn.
- **Ngực xoay bao nhiêu** là ước lượng bằng mắt, vì video chỉ có một góc quay. Sai số có thể 5–10°.
- **Chân trụ** suy ra từ phía hông. Quần dài che gối và gót nên không nhìn thấy gối gập bao nhiêu.
- **Thứ tự hông, vai, tay** đo được nhưng nhiễu. Hướng thì tin được, còn từng phần trăm giây thì không.
- **Độ lên xuống:** con số 24,5 % đo trước đây phần lớn là máy quay phóng to thu nhỏ và nhiễu ở cổ chân. Số thật khoảng 6 % chiều dài chân (vai 6,4 cm, hông 4,5 cm).
- **Điểm tựa** tính bằng cách coi cả người là một khối; bộ giữ thăng bằng có thể cho kết quả khác.
- **Vỏ ngực và bắp tay:** mô hình va chạm dùng khối bao lồi, to hơn vỏ thật. Con số ép là mức xấu nhất.

Những thứ robot không làm được: gập từng ngón, nắm tay, chỉ ngón trỏ, chữ L (bàn tay không cử động nên cổ tay phải làm thay); nghiêng đầu ngược với thân; nhún sâu như người mà vẫn thấy chân thẳng (robot lúc đứng cao nhất gối vẫn gập khoảng 30°).

## 13. Cần bạn quyết

1. **Bỏ lắc hông và nhún đều từng phách?** Cái lắc đều của v20 là do một bước trước cố ý tạo ra (`touch_up --groove`). Bản đề xuất thay nó bằng hông và nhịp lên xuống của cô ấy. Tôi khuyên bỏ, vì đây là chỗ mất tinh túy lớn nhất.
2. **Độ mạnh của cú bung:** giữ như đề xuất, hay bớt một phần ba (cuối mục 8)?

## 14. Những chỗ bản phân tích cũ cần sửa

- Phách: 145,0 phách mỗi phút (0,4138 s), không phải 0,4154 s. Bản cũ sớm khoảng 0,035 s ở đầu bài.
- Khúc 5: "chụm thì ngửa, mở ra vẫn ngửa" là sai. Chụm: lòng tay ra khán giả. Mở ra: lòng tay **úp**.
- Khúc 3: "hai tay luôn đều nhau" là sai. Tay trái cao hơn 5–7 cm lúc đầu.
- Khúc 6 "vẫy ra khán giả": không phải vẫy, mà là gập vào thái dương rồi bung ra đúng phách.
- Khúc "lời từ miệng": mu tay ra khán giả, chỉ ngửa ở 9,40 s.
- Cách ghi "dứt khoát" hay "dẻo" cho cả một khúc: nên bỏ. Mỗi phách có cả hai.
