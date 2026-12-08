# Music Learning Studio trên Windows

## Cài đặt và mở chương trình

Giải nén đầy đủ thư mục `MusicLearningSoftware` vào nơi bạn có quyền ghi. Mở PowerShell tại thư mục có `main.py`. Các lệnh dưới đây dùng Python 3.11 64-bit. Nếu máy có nhiều bản Python, có thể dùng `py -3.11` thay cho `python` ở lệnh đầu.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

- Cài đặt cơ bản dùng PySide6, pygame có PortMidi, NumPy và mido. SQLite và bộ ghi WAV dùng các mô-đun đi kèm Python hoặc PySide6. Không cần kích hoạt môi trường bằng script PowerShell.
- Piano và Guitar có tiếng tổng hợp dự phòng. Để dùng các tệp SF2 trong `assets/soundfonts`, cài FluidSynth x64 và thêm thư mục chứa DLL vào `PATH` trước khi chạy. Preset Guitar phụ thuộc vào SoundFont. [Bản phát hành FluidSynth](https://github.com/FluidSynth/fluidsynth/releases)
- Nếu muốn dùng **MP3 to MIDI**, cài thêm `.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt`. Với lỗi giải mã MP3, cài FFmpeg và thêm thư mục chứa `ffmpeg.exe` vào `PATH`; thử `ffmpeg -version`. Tách giọng/nhạc nền cần cài thêm Demucs cùng các phụ thuộc audio thích hợp. Lần chạy đầu của Demucs có thể tải mô hình. [Basic Pitch](https://github.com/spotify/basic-pitch), [FFmpeg](https://ffmpeg.org/download.html)
- Khi cập nhật một bản cũ, đóng ứng dụng rồi sao lưu `database/music_learning.db`. Có thể chép cơ sở dữ liệu cũ vào thư mục `database` của bản mới trước khi mở. Ứng dụng tự tạo bảng thư viện trong cơ sở dữ liệu hiện có.

## Kết nối nhạc cụ USB MIDI

1. Bật đàn và kết nối cổng USB truyền dữ liệu. Với cổng DIN MIDI, dùng bộ chuyển USB MIDI, nối MIDI OUT của đàn vào MIDI IN của bộ chuyển.
2. Mở **Thiết bị và ghi âm**, chọn cổng đầu vào rồi bấm **Kết nối**. Nếu chưa thấy, cắm lại, cài driver của hãng nếu mẫu đàn cần, rồi bấm **Làm mới thiết bị**. Nếu cổng đang được ứng dụng khác sử dụng, thử đóng ứng dụng đó. Nếu đã rút dây khi đang kết nối, bấm **Ngắt kết nối** trước khi làm mới.
3. Vào **Virtual Piano** hoặc **Virtual Guitar**. Chơi thử hoặc chọn **Luyện từng nốt**. Có thể bỏ chọn **Nghe tiếng đàn ảo khi đánh MIDI** nếu chỉ muốn nghe tiếng trực tiếp từ đàn.

Cổng USB của đàn phải cung cấp MIDI đầu vào mà Windows/PortMidi nhìn thấy. Cổng sạc, cổng USB chỉ truyền audio và đàn acoustic cần đầu vào âm thanh thích hợp. Màn hình Guitar nhận cao độ trong E2–D6 và chọn một vị trí dây/ngăn phù hợp theo cao độ. Âm nghe thử dùng mẫu âm của đàn ảo với phong bì cố định. Tệp MIDI lưu thời điểm nhấn/nhả, lực nhấn, kênh, đổi chương trình, pitch bend và control change như pedal, nhưng phần nghe thử không mô phỏng pedal hoặc pitch bend. [Tài liệu pygame.midi](https://www.pygame.org/docs/ref/midi.html)

## Nhập và quản lý bài hát

Trong **Virtual Guitar**, chọn **Dây buông**, một hợp âm, hoặc bấm ngăn trên từng dây ở cần đàn. Sau đó bấm một dây trên thân đàn để gảy, hoặc giữ chuột và kéo ngang qua các dây theo chiều dọc màn hình để quạt. J quạt xuống, K quạt lên. Trong **Học bài hát**, chọn ngăn được tô vàng rồi gảy dây tương ứng.

Bốn kiểu guitar dùng bản thu dây thép, nylon và guitar điện, với xử lý overdrive cho chế độ tương ứng. Virtual Piano mặc định dùng mẫu piano đứng Kawai. Ứng dụng phát các mẫu đi kèm trực tiếp qua pygame. Tùy chọn SoundFont ngoài dùng FluidSynth.

Trong **Nghe mẫu**, dấu bấm và miếng gảy xanh xuất hiện cùng tiếng đàn. Trong **Luyện từng nốt**, ngăn và miếng gảy vàng chỉ dây cần gảy. Số 0 ở đầu cần chỉ dây buông, số 1–4 trên ngăn là ngón tay gợi ý. Có thể bấm miếng gảy vàng để đặt ngăn theo gợi ý, hoặc chọn ngăn trước rồi gảy. Với MIDI nhiều bè, các nốt ngoài tầm đàn được bỏ qua và các cụm vượt số dây chơi đồng thời được rải ra.

Vào **Thư viện bài hát** để nhập `.mid` hoặc `.midi`, đổi tên hiển thị, xóa bản sao nội bộ, hoặc mở trong Piano/Guitar. Các nút **Nhập MIDI** trong đàn ảo và **Mở trong Piano/Guitar** ở trang chuyển đổi cũng đưa bài vào cùng thư viện. Các mục nhập giống hệt được dùng lại. Việc đổi tên/xóa trong thư viện áp dụng cho bản sao lưu trong SQLite.

Chế độ học nhận MIDI loại 0 và 1, tối đa 8 MB và 30.000 nốt Piano hợp lệ. Phần đọc bản nhạc bỏ kênh trống số 10 và nốt ngoài A0–C8. Guitar chỉ hiện những bài có ít nhất một nốt trong E2–D6. MP3/WAV vẫn mở ở **Music Player** hoặc dùng trang **MP3 to MIDI** nếu cần tạo bài luyện.

## Ghi MIDI và WAV

- **MIDI:** Bấm **Bắt đầu ghi MIDI**, đánh trên thiết bị đã kết nối hoặc trong Guitar/Piano ảo, rồi bấm **Dừng ghi MIDI** và **Lưu .mid**. Các nốt từ chuột/phím tắt/đàn ảo được ghi với trường độ quy ước 0,8 giây. Phần nghe mẫu không đi vào tệp MIDI. Có thể đưa bản thu MIDI quay lại thư viện nếu có nốt hợp lệ.
- **WAV:** Chọn micrô hoặc đầu vào audio interface, bấm **Chọn tệp và bắt đầu ghi WAV**, chọn nơi lưu, rồi bấm **Dừng và lưu WAV**. Thu trực tiếp từ thiết bị vào WAV PCM 16-bit. Windows cần cho phép ứng dụng desktop truy cập micrô. Khi thu tiếng guitar điện hoặc line out của đàn, chọn đầu vào của audio interface nếu Windows nhận thiết bị đó. [Quyền truy cập micrô trên Windows](https://support.microsoft.com/en-us/windows/privacy/turn-on-app-permissions-for-your-microphone-in-windows)
- Có thể ghi MIDI và WAV đồng thời bằng hai nhóm nút. Chúng tạo hai tệp với hai mốc bắt đầu riêng. Thanh trạng thái vẫn báo đang ghi khi chuyển trang. Chương trình yêu cầu dừng ghi trước khi đóng cửa sổ.

## Kiểm thử lại

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -X utf8 tests/test_piano.py
```
