# Tối ưu token cho agent art và animation

Giữ đủ ngữ cảnh để agent đọc đúng phiên bản asset, hiểu yêu cầu bàn giao và kiểm được kết quả. Đo lượng token và chất lượng đầu ra khi thay đổi cách nạp tài liệu hoặc chọn model. [OpenAI Cost Optimization](https://developers.openai.com/api/docs/guides/cost-optimization) · [Anthropic Context Windows](https://platform.claude.com/docs/en/build-with-claude/context-windows)

## Nạp đúng phần cần cho công việc

- Giữ chỉ dẫn gốc ngắn. Đặt mỗi quy tắc ở một tài liệu có thẩm quyền và dùng liên kết khi nhiều skill cùng cần quy tắc đó.
- Chọn skill theo việc đang làm. Đọc mô tả trước, rồi nạp hướng dẫn và reference cho đúng ứng dụng, phiên bản hoặc định dạng. Mở thêm reference khi gặp phụ thuộc cụ thể.
- Tìm tên file, mục hoặc thông báo liên quan trước khi đọc theo đoạn. Khi rà atlas, bắt đầu từ thiết lập importer và material của trang ảnh gặp lỗi. Mở rộng phạm vi đọc khi cần đối chiếu một quy tắc hoặc lần theo phụ thuộc.
- Giữ log đầy đủ ở file. Đưa vào ngữ cảnh lệnh đã chạy, mã thoát, lỗi có ích đầu tiên kèm vài dòng xung quanh, số lần lặp và đường dẫn tới log. Với kết quả tốt, gửi số lượng đã kiểm và hành vi quan sát được.

Các bước trên áp dụng nguyên tắc giới hạn dữ liệu gửi vào model và thu gọn kết quả công cụ khi chúng đã được xử lý. [OpenAI Latency Optimization](https://developers.openai.com/api/docs/guides/latency-optimization) · [Anthropic Manage Tool Context](https://platform.claude.com/docs/en/agents-and-tools/tool-use/manage-tool-context)

## Prompt caching và phiên mới

Prompt caching cho phép nhà cung cấp tái sử dụng phần tính toán của đoạn đầu prompt đã xử lý. Khả năng dùng lại phụ thuộc vào phần đầu prompt mà nhà cung cấp thực sự nhận, model, thời gian lưu và phạm vi cache. Một số API tự nhận diện phần đầu đủ điều kiện. Một số cho khai báo điểm cache hoặc tạo cache tường minh. [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching) · [Anthropic Prompt Caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) · [Google Gemini Context Caching](https://ai.google.dev/gemini-api/docs/caching)

Phiên mới thường gửi lịch sử mới. Nếu đoạn hội thoại cũ không còn nằm ở đầu request, phần cache của lịch sử đó thường mất lượt tái sử dụng. Phần chỉ dẫn chung vẫn có thể trúng cache khi khớp đoạn đầu, còn hiệu lực và nằm trong cùng phạm vi hỗ trợ. Trong một phiên đang mở, việc thay đổi chỉ dẫn, cấu hình model hoặc khai báo công cụ ở đầu request cũng có thể giảm cache hit. [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching) · [Anthropic Prompt Caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

Khi kiểm soát được cấu trúc request, đặt chỉ dẫn và dữ liệu dùng lại ở đầu, sau đó thêm câu hỏi, phiên bản asset và kết quả mới. Cache giúp giảm lượng tính toán lặp lại. Nội dung vẫn chiếm chỗ trong cửa sổ ngữ cảnh theo cách tính của model. Dùng số liệu `cached_tokens` hoặc trường cache read tương ứng khi API cung cấp. So sánh token đầu vào, đầu ra, chi phí và thời gian với một tác vụ tương đương. [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching) · [Anthropic Context Windows](https://platform.claude.com/docs/en/build-with-claude/context-windows)

## Khi lịch sử dài hoặc đổi việc

- **Nén ngữ cảnh** khi đang làm tiếp cùng một việc và lịch sử bắt đầu lấn chỗ cho tài liệu hoặc kết quả mới. Dùng tính năng compaction nếu client hỗ trợ. Kiểm lại mục tiêu, phiên bản file, quyết định và kiểm thử còn hiệu lực vì bản nén có thể bỏ chi tiết.
- **Mở phiên mới** khi chuyển sang một đầu việc khác hoặc cần bắt đầu từ một bàn giao ngắn, xác định rõ phiên bản. Mang theo mục tiêu, ràng buộc, quyết định đã chốt, vị trí file, kết quả kiểm, điểm chưa xác minh và bước tiếp theo. [Mẫu bàn giao](../t3/.agents/skills/t3-token-budget/references/handoff-template.md)

Sau khi nén hoặc mở phiên mới, đọc lại nguồn cho các quyết định còn ảnh hưởng tới đầu ra. Kiểm lại số liệu cache ở request kế tiếp nếu việc tái sử dụng quan trọng. [OpenAI Compaction](https://developers.openai.com/api/docs/guides/compaction) · [Anthropic Context Editing](https://platform.claude.com/docs/en/build-with-claude/context-editing)

```mermaid
flowchart TD
    task["Mục tiêu, phiên bản và dấu hiệu đạt"] --> read["Nạp skill, file và trích đoạn liên quan"]
    read --> context{"Chọn cách tiếp tục"}
    context -->|Lịch sử vừa đủ| work["Thực hiện và kiểm kết quả"]
    context -->|Cùng việc, lịch sử dài| compact["Nén và đối chiếu quyết định"]
    context -->|Đổi việc hoặc cần bàn giao| fresh["Mở phiên với tóm tắt và nguồn"]
    compact --> work
    fresh --> work
    work --> report["Ghi kết quả, giới hạn và lượng token nếu có"]
```

## Chọn model theo loại việc

Chọn theo khả năng cần thiết và thử trên vài đầu vào đại diện trước khi giao cả lô. Các mức trong bảng là lựa chọn khởi đầu. Đánh giá chất lượng, thời gian và chi phí sau số lượt phải chạy lại. [OpenAI Cost Optimization](https://developers.openai.com/api/docs/guides/cost-optimization) · [OpenAI Model Optimization](https://developers.openai.com/api/docs/guides/model-optimization)

| Việc | Lựa chọn khởi đầu | Dấu hiệu cần thêm năng lực |
| --- | --- | --- |
| Đọc nhiều file, tra tham số hoặc trích lỗi theo mẫu | Model chi phí thấp, có yêu cầu dẫn đường dẫn và dòng | Mất trường quan trọng hoặc kết luận cần đối chiếu nhiều nguồn |
| Rà danh sách hoặc xử lý hàng loạt | Dùng script cho bước có quy tắc cố định. Giao phần phân loại hoặc diễn giải có tiêu chí rõ cho model chi phí thấp | Mẫu kiểm có nhiều trường hợp sai hoặc không đủ dữ liệu đầu vào |
| Chẩn đoán lỗi qua nhiều ứng dụng hoặc chọn cách tích hợp | Model có năng lực suy luận cao hơn, kèm đầu vào và yêu cầu kiểm cụ thể | Các giải thích mâu thuẫn hoặc còn thiếu kiểm tra trong ứng dụng đích |
| Soát bố cục, silhouette hay chuyển động | Model hỗ trợ đúng loại đầu vào hình ảnh hoặc video, kèm ảnh hoặc clip tiêu biểu và tiêu chí đánh giá | Cần xem đầy đủ nhịp, chuyển cảnh hoặc nhiều lớp chồng nhau |

## Gom tác vụ định kỳ

Gom tác vụ có cùng nguồn và tiêu chí, chẳng hạn kiểm tên file hay đối chiếu danh mục asset. Dùng mã hoặc đường dẫn ổn định cho từng mục, lưu kết quả theo mục để có thể chạy lại phần lỗi và bỏ qua bản đã kiểm khi đầu vào chưa đổi. Khi cần gọi model cho nhiều mục độc lập và có thể chờ, dùng khả năng xử lý bất đồng bộ theo lô nếu API hỗ trợ. Duy trì cùng tiêu chí kiểm cho cả các mục được chạy lại. [OpenAI Batch API](https://developers.openai.com/api/docs/guides/batch) · [Anthropic Batch Processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing)

## Checklist

- [ ] Đã nạp đúng skill, đoạn file và phiên bản asset phục vụ bước hiện tại.
- [ ] Có đường dẫn tới log gốc và đủ chi tiết để tái hiện lỗi đã nêu.
- [ ] Nếu đổi phiên hoặc nén, phiên tiếp theo có đủ quyết định và mốc kiểm để tiếp tục.
- [ ] Nếu giao lô cho model chi phí thấp, đã so đầu ra mẫu với tiêu chí và kiểm các trường hợp khó.
- [ ] Nếu đánh giá mức tiết kiệm, đã ghi token, cache hit nếu đo được, thời gian, số lượt chạy lại và kết quả kiểm chất lượng.
