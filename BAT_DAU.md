# Music Learning Studio

Giải nén cả thư mục rồi mở `MoUngDung.cmd`. Nếu máy chưa có thư viện Python, cài Python 3.11, bật tùy chọn **Add Python to PATH**, rồi chạy lệnh sau trong thư mục vừa giải nén.

```powershell
python -m pip install -r requirements.txt
```

## Chơi nhạc

- **Guitar Studio** có acoustic, cổ điển, single-coil và humbucker. **Bass Studio** là mục riêng, có bốn dây E–A–D–G. Âm bass được tổng hợp. Bấm trên cần đàn để chọn ngăn, rồi gảy trên thân đàn hoặc dùng phím số tương ứng với dây. Bật **Bấm ngăn để phát** nếu muốn nghe ngay khi bấm ngăn.
- Trong **Chơi tự do** của guitar, dùng các phím hiện trên nút hợp âm, **J/K** để quạt xuống/lên và **Space** để chuyển hợp âm. Chọn **Rải dây** để nghe từng dây lần lượt.
- Trong **Học bài hát**, nghe mẫu, đổi tốc độ hoặc luyện từng nốt theo TAB, khuông nhạc hay piano roll. Bass hạ hoặc nâng quãng tám cho các nốt nằm ngoài tầm dây. MIDI nhập vào có thể mở lại trong **Thư viện bài hát**.
- **Piano Studio** có 88 phím, nút nốt bấm được, bài mẫu, luyện từng nốt và nhập MIDI.
- **Nhịp luyện** có BPM riêng để tập cùng máy đếm nhịp. Bật **Đệm C · Am · F · G** và **Bật nhịp** để nghe vòng đệm piano và bass. Tốc độ phát bài mẫu chỉnh ở mục **Tốc độ**.

Các mục nhạc lý, luyện nốt, luyện tiết tấu, thư viện và ghi âm vẫn nằm ở menu bên trái. Xem `HUONG_DAN_WINDOWS.md` để biết cách cài các thành phần tùy chọn cho MIDI, SoundFont và chuyển MP3.

## Chọn nhạc cụ ở thanh bên

Bấm trực tiếp **Organ điện tử**, **Violin**, **Bass Studio** hoặc tên nhạc cụ khác ở thanh bên trái. Cuộn thanh bên để xem đủ 31 mục bên cạnh Piano, Guitar và Bass. Mỗi nút mở một trang luyện riêng.

- **Bàn phím** gồm organ điện tử, đại phong cầm, piano điện, accordion và synthesizer.
- **Dây kéo** gồm violin, viola, cello, contrabass và đàn nhị. Mỗi hàng là một dây. Cột 0 là dây buông, mỗi cột kế tiếp tăng một nửa cung. Bấm hoặc giữ ô nốt để nghe cao độ.
- **Dây gảy** gồm ukulele, mandolin, banjo 5 dây, đàn nguyệt, harp, đàn tranh và đàn bầu.
- **Nhạc cụ hơi** gồm recorder, flute, clarinet, saxophone alto, trumpet, oboe, trombone và harmonica Đô. Harmonica ghi số lỗ và chiều hơi. Các nhạc cụ hơi khác có bảng cao độ để luyện nốt và giai điệu.
- **Gõ định âm** gồm xylophone, marimba, vibraphone và glockenspiel.
- **Gõ tiết tấu** gồm bộ trống và cajón. Dùng **Gõ đúng nhịp** để nghe bốn nhịp đếm vào, sau đó gõ khi ô sáng. MIDI trống dùng kênh 10 và được giữ trong phiên đang mở.

**Nghe mẫu** phát bài bằng âm sắc đã chọn. **Luyện từng bước** đánh dấu các nốt cần chơi bằng màu vàng. Bài MIDI giai điệu được lưu trong thư viện chung và điều chỉnh cho vừa quãng hoặc bộ nốt của nhạc cụ. Các nhạc cụ mới dùng âm thanh tổng hợp để luyện cao độ và tiết tấu. Kỹ thuật thật như vĩ, hơi và độ rung vẫn cần thực hành trên nhạc cụ.
