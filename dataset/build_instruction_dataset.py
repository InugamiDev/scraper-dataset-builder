#!/usr/bin/env python3
"""
Instruction Dataset Builder for Vietnamese Legal LLM Fine-tuning.

This module generates instruction-tuning datasets in JSONL format with four types:
a) Legal QA - Questions about legal definitions, time limits, conditions
b) Summarization - Summarize legal articles into plain Vietnamese
c) Reasoning scenarios - Apply law to factual situations
d) Contract generation - Draft contracts from bullet-point requirements

Output format: {"instruction": "...", "input": "...", "output": "..."}
All content is in Vietnamese.
"""

import json
import random
import re
import logging
from pathlib import Path
from typing import List, Dict, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Project directories
PROJECT_ROOT = Path(__file__).parent.parent
CLEAN_DIR = PROJECT_ROOT / "clean"
OUTPUT_FILE = Path(__file__).parent / "legal_instructions.jsonl"

# ============================================================================
# HAND-CRAFTED HIGH-QUALITY SEED EXAMPLES
# These are carefully written examples to bootstrap dataset quality
# ============================================================================

# --- TYPE A: LEGAL QA EXAMPLES ---
# Format:
# instruction: "Thời hiệu khởi kiện tranh chấp hợp đồng dân sự là bao lâu?"
# input: "" (empty)
# output: proper legal explanation

SEED_LEGAL_QA = [
    {
        "instruction": "Thời hiệu khởi kiện tranh chấp hợp đồng dân sự là bao lâu?",
        "input": "",
        "output": "Theo Điều 429 Bộ luật Dân sự 2015, thời hiệu khởi kiện để yêu cầu Tòa án giải quyết tranh chấp hợp đồng là 03 năm, kể từ ngày người có quyền yêu cầu biết hoặc phải biết quyền và lợi ích hợp pháp của mình bị xâm phạm. Sau thời hạn này, quyền khởi kiện sẽ bị mất, trừ trường hợp pháp luật có quy định khác."
    },
    {
        "instruction": "Người lao động được nghỉ phép năm bao nhiêu ngày theo quy định?",
        "input": "",
        "output": "Theo Điều 113 Bộ luật Lao động 2019, người lao động làm việc đủ 12 tháng cho một người sử dụng lao động được nghỉ hằng năm và hưởng nguyên lương như sau: 12 ngày làm việc đối với người làm công việc trong điều kiện bình thường; 14 ngày làm việc đối với người lao động chưa thành niên, người lao động là người khuyết tật, người làm nghề, công việc nặng nhọc, độc hại, nguy hiểm; 16 ngày làm việc đối với người làm nghề, công việc đặc biệt nặng nhọc, độc hại, nguy hiểm. Số ngày nghỉ hằng năm được tăng thêm theo thâm niên: cứ 05 năm làm việc cho một người sử dụng lao động thì số ngày nghỉ hằng năm được tăng thêm 01 ngày."
    },
    {
        "instruction": "Thế nào là hợp đồng vô hiệu do bị lừa dối?",
        "input": "",
        "output": "Theo Điều 127 Bộ luật Dân sự 2015, lừa dối trong giao dịch dân sự là hành vi cố ý của một bên hoặc người thứ ba nhằm làm cho bên kia hiểu sai lệch về chủ thể, tính chất của đối tượng hoặc nội dung của giao dịch dân sự nên đã xác lập giao dịch đó. Khi một bên tham gia giao dịch dân sự do bị lừa dối thì có quyền yêu cầu Tòa án tuyên bố giao dịch dân sự đó là vô hiệu. Thời hiệu yêu cầu Tòa án tuyên bố giao dịch dân sự vô hiệu do bị lừa dối là 02 năm kể từ ngày người bị lừa dối biết hoặc phải biết giao dịch được xác lập do bị lừa dối."
    },
    {
        "instruction": "Mức lương tối thiểu vùng áp dụng như thế nào?",
        "input": "",
        "output": "Lương tối thiểu vùng là mức lương thấp nhất mà người sử dụng lao động phải trả cho người lao động làm việc trong điều kiện lao động bình thường. Mức lương này được Chính phủ quy định và điều chỉnh hàng năm theo từng vùng (Vùng I, II, III, IV). Người sử dụng lao động có trách nhiệm trả lương cho người lao động không thấp hơn mức lương tối thiểu. Mức lương tối thiểu được xác định dựa trên nhu cầu sống tối thiểu của người lao động và gia đình, điều kiện kinh tế - xã hội, mức tiền lương trên thị trường lao động."
    },
    {
        "instruction": "Điều kiện để được hưởng bảo hiểm thất nghiệp là gì?",
        "input": "",
        "output": "Theo Luật Việc làm 2013 và các văn bản hướng dẫn, người lao động được hưởng trợ cấp thất nghiệp khi có đủ các điều kiện: (1) Chấm dứt hợp đồng lao động hoặc hợp đồng làm việc, trừ các trường hợp bị sa thải do vi phạm kỷ luật; (2) Đã đóng bảo hiểm thất nghiệp từ đủ 12 tháng trở lên trong thời gian 24 tháng trước khi chấm dứt hợp đồng; (3) Đã đăng ký thất nghiệp tại trung tâm dịch vụ việc làm trong thời hạn 03 tháng kể từ ngày chấm dứt hợp đồng; (4) Chưa tìm được việc làm sau 15 ngày kể từ ngày đăng ký thất nghiệp."
    },
    {
        "instruction": "Quyền sở hữu tài sản được chuyển giao từ thời điểm nào trong hợp đồng mua bán?",
        "input": "",
        "output": "Theo Điều 161 và Điều 440 Bộ luật Dân sự 2015, quyền sở hữu đối với tài sản mua bán được chuyển giao cho bên mua kể từ thời điểm tài sản được chuyển giao, trừ trường hợp các bên có thỏa thuận khác hoặc pháp luật có quy định khác. Đối với tài sản phải đăng ký quyền sở hữu theo quy định của pháp luật, quyền sở hữu được chuyển giao kể từ thời điểm đăng ký, trừ trường hợp pháp luật có quy định khác. Thời điểm chuyển giao tài sản là thời điểm bên mua hoặc người được bên mua chỉ định nhận tài sản từ bên bán."
    },
    {
        "instruction": "Người sử dụng lao động có được đơn phương chấm dứt hợp đồng lao động không?",
        "input": "",
        "output": "Theo Điều 36 Bộ luật Lao động 2019, người sử dụng lao động có quyền đơn phương chấm dứt hợp đồng lao động trong các trường hợp: (1) Người lao động thường xuyên không hoàn thành công việc; (2) Người lao động bị ốm đau, tai nạn đã điều trị liên tục một thời gian dài theo quy định; (3) Do thiên tai, hỏa hoạn, dịch bệnh nguy hiểm hoặc do di dời, thu hẹp sản xuất theo yêu cầu của cơ quan nhà nước có thẩm quyền; (4) Người lao động không có mặt tại nơi làm việc sau thời hạn tạm hoãn hợp đồng; (5) Người lao động đủ tuổi nghỉ hưu theo quy định. Tuy nhiên, người sử dụng lao động phải báo trước cho người lao động theo thời hạn quy định."
    },
    {
        "instruction": "Hợp đồng lao động có những loại nào theo quy định pháp luật?",
        "input": "",
        "output": "Theo Điều 20 Bộ luật Lao động 2019, hợp đồng lao động phải được giao kết theo một trong các loại sau: (1) Hợp đồng lao động không xác định thời hạn: là hợp đồng mà trong đó hai bên không xác định thời hạn, thời điểm chấm dứt hiệu lực của hợp đồng; (2) Hợp đồng lao động xác định thời hạn: là hợp đồng mà trong đó hai bên xác định thời hạn, thời điểm chấm dứt hiệu lực của hợp đồng trong khoảng thời gian từ đủ 12 tháng đến 36 tháng. Khi hợp đồng lao động xác định thời hạn hết hạn mà người lao động vẫn tiếp tục làm việc thì trong thời hạn 30 ngày phải giao kết hợp đồng mới; nếu không giao kết hợp đồng mới thì hợp đồng đã giao kết trở thành hợp đồng không xác định thời hạn."
    },
    {
        "instruction": "Độ tuổi kết hôn theo quy định pháp luật Việt Nam là bao nhiêu?",
        "input": "",
        "output": "Theo Điều 8 Luật Hôn nhân và Gia đình 2014, điều kiện kết hôn về độ tuổi quy định: Nam từ đủ 20 tuổi trở lên, nữ từ đủ 18 tuổi trở lên. Việc kết hôn do nam và nữ tự nguyện quyết định, không bên nào được ép buộc, lừa dối bên nào. Ngoài ra, việc kết hôn không thuộc các trường hợp cấm: kết hôn giả tạo, tảo hôn, cưỡng ép kết hôn, lừa dối kết hôn, người đang có vợ/chồng, người mất năng lực hành vi dân sự, và những người có quan hệ huyết thống theo quy định."
    },
    {
        "instruction": "Thế nào là tội phạm theo quy định của Bộ luật Hình sự?",
        "input": "",
        "output": "Theo Điều 8 Bộ luật Hình sự 2015, tội phạm là hành vi nguy hiểm cho xã hội được quy định trong Bộ luật Hình sự, do người có năng lực trách nhiệm hình sự hoặc pháp nhân thương mại thực hiện một cách cố ý hoặc vô ý, xâm phạm độc lập, chủ quyền, thống nhất, toàn vẹn lãnh thổ Tổ quốc, xâm phạm chế độ chính trị, chế độ kinh tế, nền văn hóa, quốc phòng, an ninh, trật tự, an toàn xã hội, quyền, lợi ích hợp pháp của tổ chức, xâm phạm quyền con người, quyền, lợi ích hợp pháp của công dân, xâm phạm những lĩnh vực khác của trật tự pháp luật xã hội chủ nghĩa mà theo quy định của Bộ luật này phải bị xử lý hình sự."
    },
]

# --- TYPE B: SUMMARIZATION EXAMPLES ---
# Format:
# instruction: "Tóm tắt nội dung pháp lý sau:"
# input: one article/section
# output: 1-4 sentence plain Vietnamese summary

SEED_SUMMARIZATION = [
    {
        "instruction": "Tóm tắt nội dung pháp lý sau:",
        "input": "Điều 429. Thời hiệu khởi kiện về hợp đồng\nThời hiệu khởi kiện để yêu cầu Tòa án giải quyết tranh chấp hợp đồng là 03 năm, kể từ ngày người có quyền yêu cầu biết hoặc phải biết quyền và lợi ích hợp pháp của mình bị xâm phạm.",
        "output": "Điều luật quy định thời hạn khởi kiện tranh chấp hợp đồng là 3 năm, tính từ khi bên bị xâm phạm biết quyền lợi của mình bị vi phạm. Quá thời hạn này, quyền khởi kiện sẽ hết hiệu lực."
    },
    {
        "instruction": "Tóm tắt nội dung pháp lý sau:",
        "input": "Điều 113. Nghỉ hằng năm\n1. Người lao động làm việc đủ 12 tháng cho một người sử dụng lao động thì được nghỉ hằng năm, hưởng nguyên lương theo hợp đồng lao động như sau:\na) 12 ngày làm việc đối với người làm công việc trong điều kiện bình thường;\nb) 14 ngày làm việc đối với người lao động chưa thành niên, lao động là người khuyết tật, người làm nghề, công việc nặng nhọc, độc hại, nguy hiểm;\nc) 16 ngày làm việc đối với người làm nghề, công việc đặc biệt nặng nhọc, độc hại, nguy hiểm.",
        "output": "Người lao động làm đủ 12 tháng được nghỉ phép năm hưởng nguyên lương: 12 ngày với công việc bình thường, 14 ngày với người chưa thành niên/khuyết tật/công việc nặng nhọc, và 16 ngày với công việc đặc biệt nặng nhọc. Đây là quyền lợi cơ bản của người lao động theo Bộ luật Lao động."
    },
    {
        "instruction": "Tóm tắt nội dung pháp lý sau:",
        "input": "Điều 127. Giao dịch dân sự vô hiệu do bị lừa dối, đe dọa, cưỡng ép\n1. Khi một bên tham gia giao dịch dân sự do bị lừa dối hoặc bị đe dọa, cưỡng ép thì có quyền yêu cầu Tòa án tuyên bố giao dịch dân sự đó là vô hiệu.\n2. Lừa dối trong giao dịch dân sự là hành vi cố ý của một bên hoặc của người thứ ba nhằm làm cho bên kia hiểu sai lệch về chủ thể, tính chất của đối tượng hoặc nội dung của giao dịch dân sự nên đã xác lập giao dịch đó.",
        "output": "Nếu một bên tham gia giao dịch dân sự do bị lừa dối hoặc bị đe dọa, cưỡng ép, bên đó có quyền yêu cầu Tòa án tuyên giao dịch vô hiệu. Lừa dối được hiểu là hành vi cố ý khiến bên kia hiểu sai về chủ thể, đối tượng hoặc nội dung giao dịch."
    },
    {
        "instruction": "Tóm tắt nội dung pháp lý sau:",
        "input": "Điều 36. Quyền đơn phương chấm dứt hợp đồng lao động của người sử dụng lao động\n1. Người sử dụng lao động có quyền đơn phương chấm dứt hợp đồng lao động trong trường hợp sau đây:\na) Người lao động thường xuyên không hoàn thành công việc theo hợp đồng lao động được xác định theo tiêu chí đánh giá mức độ hoàn thành công việc trong quy chế của người sử dụng lao động;\nb) Người lao động bị ốm đau, tai nạn đã điều trị 12 tháng liên tục đối với người làm việc theo hợp đồng lao động không xác định thời hạn hoặc đã điều trị 06 tháng liên tục đối với người làm việc theo hợp đồng lao động xác định thời hạn có thời hạn từ 12 tháng đến 36 tháng hoặc quá nửa thời hạn hợp đồng lao động đối với người làm việc theo hợp đồng lao động xác định thời hạn có thời hạn dưới 12 tháng mà khả năng lao động chưa hồi phục.",
        "output": "Người sử dụng lao động có quyền đơn phương chấm dứt hợp đồng khi người lao động thường xuyên không hoàn thành công việc hoặc bị ốm đau, tai nạn điều trị dài ngày (12 tháng với hợp đồng không thời hạn, 6 tháng với hợp đồng có thời hạn) mà chưa hồi phục."
    },
    {
        "instruction": "Tóm tắt nội dung pháp lý sau:",
        "input": "Điều 8. Điều kiện kết hôn\n1. Nam, nữ kết hôn với nhau phải tuân theo các điều kiện sau đây:\na) Nam từ đủ 20 tuổi trở lên, nữ từ đủ 18 tuổi trở lên;\nb) Việc kết hôn do nam và nữ tự nguyện quyết định;\nc) Không bị mất năng lực hành vi dân sự;\nd) Việc kết hôn không thuộc một trong các trường hợp cấm kết hôn theo quy định tại các điểm a, b, c và d khoản 2 Điều 5 của Luật này.",
        "output": "Điều kiện kết hôn theo Luật Hôn nhân và Gia đình gồm: nam đủ 20 tuổi, nữ đủ 18 tuổi; tự nguyện; không mất năng lực hành vi dân sự; và không thuộc trường hợp cấm kết hôn (như kết hôn giả, cưỡng ép, người có vợ/chồng, hoặc có quan hệ huyết thống gần)."
    },
]

# --- TYPE C: REASONING SCENARIO EXAMPLES ---
# Format:
# instruction: question about a factual scenario
# input: scenario description
# output: legal analysis

SEED_REASONING = [
    {
        "instruction": "Trong tình huống sau, bên thuê có vi phạm hợp đồng không?",
        "input": "Anh A thuê nhà của bà B với thời hạn 12 tháng, tiền thuê 5 triệu/tháng, thanh toán vào ngày 5 hàng tháng. Đến tháng thứ 4, anh A trả tiền vào ngày 15, chậm 10 ngày so với thỏa thuận. Bà B muốn chấm dứt hợp đồng ngay lập tức.",
        "output": "Anh A có vi phạm nghĩa vụ thanh toán đúng hạn theo hợp đồng thuê nhà (chậm 10 ngày). Tuy nhiên, theo Điều 428 Bộ luật Dân sự 2015, bà B chưa thể đơn phương chấm dứt hợp đồng ngay lập tức vì: (1) Cần xem xét mức độ vi phạm có nghiêm trọng không - việc chậm 10 ngày lần đầu thường không được coi là vi phạm nghiêm trọng; (2) Bà B cần thông báo và cho anh A thời hạn khắc phục; (3) Nếu trong hợp đồng có điều khoản về chậm thanh toán, cần áp dụng điều khoản đó trước. Bà B có thể yêu cầu anh A thanh toán đúng hạn, áp dụng phạt vi phạm (nếu có thỏa thuận), nhưng chưa đủ căn cứ để đơn phương chấm dứt hợp đồng ngay lập tức."
    },
    {
        "instruction": "Người lao động trong trường hợp sau có được bồi thường khi bị sa thải không?",
        "input": "Chị C làm việc tại công ty X được 3 năm theo hợp đồng không xác định thời hạn. Công ty bất ngờ thông báo sa thải chị C với lý do \"tái cơ cấu\" và yêu cầu chị nghỉ việc ngay trong ngày, không báo trước.",
        "output": "Theo Bộ luật Lao động 2019, công ty X đã vi phạm nghiêm trọng quy định về chấm dứt hợp đồng lao động: (1) Điều 36 quy định người sử dụng lao động phải báo trước ít nhất 45 ngày đối với hợp đồng không xác định thời hạn; (2) \"Tái cơ cấu\" thuộc trường hợp thay đổi cơ cấu, công nghệ theo Điều 42, cần lập phương án sử dụng lao động, ưu tiên đào tạo lại. Chị C được quyền yêu cầu: (a) Tiền lương những ngày không được báo trước (45 ngày); (b) Trợ cấp mất việc làm theo Điều 47 (mỗi năm làm việc = 1 tháng lương, tối thiểu 2 tháng lương); (c) Có thể khiếu nại hoặc khởi kiện ra Tòa án về việc đơn phương chấm dứt hợp đồng trái pháp luật."
    },
    {
        "instruction": "Hợp đồng vay tiền trong tình huống sau có hợp pháp không?",
        "input": "Ông D cho bà E vay 200 triệu đồng với lãi suất 5%/tháng (tương đương 60%/năm). Hai bên lập hợp đồng bằng văn bản có chữ ký và người làm chứng.",
        "output": "Hợp đồng vay tiền giữa ông D và bà E có vấn đề pháp lý về lãi suất. Theo Điều 468 Bộ luật Dân sự 2015, lãi suất vay do các bên thỏa thuận nhưng không được vượt quá 20%/năm của khoản tiền vay. Lãi suất 5%/tháng (60%/năm) vượt quá 3 lần mức lãi suất tối đa cho phép. Hậu quả pháp lý: (1) Phần lãi suất vượt quá 20%/năm không có hiệu lực, bà E chỉ phải trả lãi tối đa 20%/năm; (2) Nếu ông D cố tình đòi lãi suất cao (trên 100%/năm) có thể bị xử lý về tội cho vay lãi nặng theo Điều 201 Bộ luật Hình sự 2015; (3) Phần hợp đồng về gốc vay vẫn có hiệu lực. Bà E có quyền yêu cầu Tòa án điều chỉnh lãi suất về mức hợp pháp."
    },
    {
        "instruction": "Trong trường hợp này, ai chịu trách nhiệm bồi thường thiệt hại?",
        "input": "Anh F đặt mua một chiếc điện thoại online từ cửa hàng G. Khi giao hàng, shipper làm rơi vỡ điện thoại. Anh F yêu cầu cửa hàng G bồi thường nhưng cửa hàng từ chối vì cho rằng lỗi do shipper.",
        "output": "Theo quy định của Bộ luật Dân sự 2015 về hợp đồng mua bán và vận chuyển: (1) Điều 440 quy định rủi ro đối với tài sản mua bán được chuyển cho bên mua kể từ thời điểm bên mua nhận tài sản - anh F chưa nhận nên rủi ro vẫn thuộc về người bán; (2) Cửa hàng G có quan hệ hợp đồng trực tiếp với anh F, có nghĩa vụ giao hàng đúng chất lượng; (3) Shipper là bên thứ ba do cửa hàng G thuê để thực hiện nghĩa vụ giao hàng. Kết luận: Cửa hàng G phải chịu trách nhiệm với anh F (giao điện thoại mới hoặc hoàn tiền). Sau đó, cửa hàng G có quyền yêu cầu đơn vị vận chuyển/shipper bồi thường theo hợp đồng vận chuyển riêng."
    },
    {
        "instruction": "Trường hợp sau đây có cấu thành tội phạm không?",
        "input": "Anh H (17 tuổi) lấy trộm chiếc xe đạp trị giá 3 triệu đồng của hàng xóm để đi chơi, sau đó trả lại nguyên vẹn. Hàng xóm vẫn muốn truy cứu trách nhiệm hình sự.",
        "output": "Phân tích theo Bộ luật Hình sự 2015: (1) Về tội danh: Hành vi lấy trộm tài sản 3 triệu đồng cấu thành tội Trộm cắp tài sản theo Điều 173 (tài sản từ 2 triệu đồng trở lên); (2) Về độ tuổi: Anh H 17 tuổi đủ tuổi chịu trách nhiệm hình sự về tội ít nghiêm trọng (Điều 12); (3) Các tình tiết giảm nhẹ: người chưa thành niên phạm tội, phạm tội lần đầu, đã trả lại tài sản nguyên vẹn, tài sản trị giá thấp. Khả năng xử lý: Với các tình tiết trên, cơ quan có thẩm quyền có thể áp dụng biện pháp thay thế xử lý hình sự (giáo dục tại xã/phường, hòa giải) thay vì truy cứu hình sự, đặc biệt nếu có sự đồng ý của bị hại và gia đình."
    },
]

# --- TYPE D: CONTRACT GENERATION EXAMPLES ---
# Format:
# instruction: "Soạn thảo hợp đồng ..."
# input: bullet list of facts (parties, amounts, term)
# output: short but structurally realistic contract

SEED_CONTRACT_GENERATION = [
    {
        "instruction": "Soạn thảo hợp đồng vay tiền giữa hai cá nhân.",
        "input": "- Bên cho vay: Nguyễn Văn A, CCCD 001234567890\n- Bên vay: Trần Thị B, CCCD 001234567891\n- Số tiền vay: 100 triệu đồng\n- Lãi suất: 6%/năm\n- Thời hạn: 12 tháng\n- Mục đích: kinh doanh buôn bán",
        "output": """HỢP ĐỒNG VAY TIỀN

Căn cứ Bộ luật Dân sự 2015;

Hôm nay, ngày ... tháng ... năm ..., tại ...

BÊN CHO VAY (BÊN A): Ông Nguyễn Văn A
CCCD số: 001234567890

BÊN VAY (BÊN B): Bà Trần Thị B
CCCD số: 001234567891

Hai bên thỏa thuận ký kết hợp đồng vay tiền với nội dung sau:

Điều 1. Số tiền vay: 100.000.000 đồng (Một trăm triệu đồng)
Điều 2. Mục đích vay: Kinh doanh buôn bán
Điều 3. Thời hạn vay: 12 tháng kể từ ngày ký
Điều 4. Lãi suất: 6%/năm (0.5%/tháng)
Điều 5. Phương thức trả: Trả gốc và lãi một lần khi đến hạn, hoặc trả lãi hàng tháng theo thỏa thuận
Điều 6. Bên B cam kết sử dụng tiền vay đúng mục đích và trả đủ gốc lãi đúng hạn

Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.

BÊN A                    BÊN B
(Ký, ghi rõ họ tên)     (Ký, ghi rõ họ tên)"""
    },
    {
        "instruction": "Soạn thảo hợp đồng thuê nhà ở.",
        "input": "- Bên cho thuê: Lê Văn C, địa chỉ nhà 123 Nguyễn Trãi, Quận 1\n- Bên thuê: Phạm Thị D\n- Địa chỉ thuê: Căn hộ 45m2 tại chung cư XYZ, Quận 7\n- Giá thuê: 8 triệu/tháng\n- Đặt cọc: 2 tháng tiền thuê\n- Thời hạn: 24 tháng",
        "output": """HỢP ĐỒNG THUÊ NHÀ Ở

Căn cứ Bộ luật Dân sự 2015 và Luật Nhà ở 2014;

Hôm nay, ngày ... tháng ... năm ..., tại ...

BÊN CHO THUÊ (BÊN A): Ông Lê Văn C
Địa chỉ: 123 Nguyễn Trãi, Quận 1

BÊN THUÊ (BÊN B): Bà Phạm Thị D

Điều 1. Đối tượng thuê
Căn hộ diện tích 45m2 tại chung cư XYZ, Quận 7, TP.HCM

Điều 2. Thời hạn thuê: 24 tháng
Từ ngày .../..../.... đến ngày .../..../....

Điều 3. Giá thuê và thanh toán
- Tiền thuê: 8.000.000 đồng/tháng
- Tiền đặt cọc: 16.000.000 đồng (02 tháng tiền thuê)
- Thanh toán: Vào ngày 05 hàng tháng

Điều 4. Các chi phí khác
Bên B chịu tiền điện, nước, internet theo thực tế sử dụng

Điều 5. Quyền và nghĩa vụ
Bên A: Giao nhà đúng hiện trạng, bảo đảm quyền sử dụng ổn định
Bên B: Sử dụng đúng mục đích, trả tiền đúng hạn, bảo quản tài sản

Điều 6. Chấm dứt hợp đồng
Thông báo trước 30 ngày nếu muốn chấm dứt trước hạn

Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.

BÊN CHO THUÊ              BÊN THUÊ
(Ký, ghi rõ họ tên)       (Ký, ghi rõ họ tên)"""
    },
    {
        "instruction": "Soạn thảo hợp đồng lao động xác định thời hạn.",
        "input": "- Công ty: Công ty TNHH ABC, MST 0123456789\n- Người lao động: Hoàng Văn E, sinh 1995\n- Vị trí: Nhân viên kinh doanh\n- Lương: 15 triệu/tháng\n- Thời hạn: 24 tháng\n- Thử việc: 2 tháng, lương 85%",
        "output": """HỢP ĐỒNG LAO ĐỘNG
(Loại xác định thời hạn)

Căn cứ Bộ luật Lao động 2019;

Hôm nay, ngày ... tháng ... năm ..., tại ...

BÊN A (NGƯỜI SỬ DỤNG LAO ĐỘNG):
Công ty TNHH ABC
Mã số thuế: 0123456789
Đại diện: ..., Chức vụ: Giám đốc

BÊN B (NGƯỜI LAO ĐỘNG):
Ông Hoàng Văn E, sinh năm 1995
CCCD số: ...

Hai bên thỏa thuận ký hợp đồng lao động với nội dung:

Điều 1. Công việc và địa điểm
- Chức danh: Nhân viên kinh doanh
- Công việc: Tìm kiếm khách hàng, chăm sóc khách hàng, đạt chỉ tiêu doanh số
- Địa điểm: Trụ sở công ty

Điều 2. Thời hạn hợp đồng
- Loại hợp đồng: Xác định thời hạn 24 tháng
- Thử việc: 02 tháng (từ .../... đến .../...)

Điều 3. Tiền lương
- Lương chính thức: 15.000.000 đồng/tháng
- Lương thử việc: 12.750.000 đồng/tháng (85%)
- Ngày trả lương: Ngày 10 hàng tháng

Điều 4. Thời giờ làm việc
- 8 giờ/ngày, 5 ngày/tuần (Thứ 2 - Thứ 6)
- Nghỉ phép: 12 ngày/năm

Điều 5. Bảo hiểm
Bên A đóng BHXH, BHYT, BHTN cho Bên B theo quy định

Điều 6. Quyền và nghĩa vụ
Theo quy định của Bộ luật Lao động và nội quy công ty

Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.

BÊN A                         BÊN B
(Ký, đóng dấu)               (Ký, ghi rõ họ tên)"""
    },
    {
        "instruction": "Soạn thảo giấy ủy quyền.",
        "input": "- Bên ủy quyền: Ngô Thị F, CCCD 012345678901\n- Bên được ủy quyền: Ngô Văn G (con trai), CCCD 012345678902\n- Nội dung: Nhận lương hưu thay mẹ tại BHXH quận Tân Bình\n- Thời hạn: 6 tháng",
        "output": """GIẤY ỦY QUYỀN

Căn cứ Bộ luật Dân sự 2015;

Hôm nay, ngày ... tháng ... năm ..., tại ...

BÊN ỦY QUYỀN (BÊN A):
Bà Ngô Thị F
CCCD số: 012345678901
Địa chỉ: ...

BÊN ĐƯỢC ỦY QUYỀN (BÊN B):
Ông Ngô Văn G (con trai)
CCCD số: 012345678902
Địa chỉ: ...

Điều 1. Nội dung ủy quyền
Bên A ủy quyền cho Bên B thay mặt và nhân danh Bên A thực hiện:
- Nhận tiền lương hưu hàng tháng của Bên A
- Ký nhận các giấy tờ liên quan
- Tại: Bảo hiểm xã hội Quận Tân Bình, TP.HCM

Điều 2. Thời hạn ủy quyền
06 tháng, từ ngày .../..../.... đến ngày .../..../....

Điều 3. Cam kết
- Bên B cam kết thực hiện đúng phạm vi ủy quyền
- Bên B không được ủy quyền lại cho người khác
- Bên A chịu trách nhiệm về hành vi của Bên B trong phạm vi ủy quyền

Giấy ủy quyền lập thành 02 bản, mỗi bên giữ 01 bản.

BÊN ỦY QUYỀN              BÊN ĐƯỢC ỦY QUYỀN
(Ký, ghi rõ họ tên)       (Ký, ghi rõ họ tên)

XÁC NHẬN CỦA UBND (nếu cần):"""
    },
    {
        "instruction": "Soạn thảo hợp đồng mua bán xe máy giữa hai cá nhân.",
        "input": "- Bên bán: Trương Văn H\n- Bên mua: Đinh Thị K\n- Xe: Honda Wave Alpha, biển số 59-X1 12345, năm 2020\n- Giá bán: 18 triệu đồng\n- Thanh toán: Tiền mặt một lần",
        "output": """HỢP ĐỒNG MUA BÁN XE MÁY

Căn cứ Bộ luật Dân sự 2015;

Hôm nay, ngày ... tháng ... năm ..., tại ...

BÊN BÁN (BÊN A): Ông Trương Văn H
CCCD số: ...
Địa chỉ: ...

BÊN MUA (BÊN B): Bà Đinh Thị K
CCCD số: ...
Địa chỉ: ...

Điều 1. Đối tượng mua bán
- Loại xe: Honda Wave Alpha
- Biển số đăng ký: 59-X1 12345
- Năm sản xuất: 2020
- Số khung: ..., Số máy: ...
- Tình trạng: Đang sử dụng tốt, đầy đủ giấy tờ

Điều 2. Giá bán
18.000.000 đồng (Mười tám triệu đồng)

Điều 3. Phương thức thanh toán
Bên B thanh toán một lần bằng tiền mặt cho Bên A ngay khi ký hợp đồng

Điều 4. Giao xe và giấy tờ
Bên A giao xe và toàn bộ giấy tờ (đăng ký xe, bảo hiểm) cho Bên B ngay sau khi nhận đủ tiền

Điều 5. Cam kết
- Bên A cam kết xe thuộc quyền sở hữu hợp pháp, không tranh chấp, không thế chấp
- Bên A hỗ trợ Bên B làm thủ tục sang tên
- Chi phí sang tên do Bên B chịu

Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.

BÊN BÁN                   BÊN MUA
(Ký, ghi rõ họ tên)       (Ký, ghi rõ họ tên)"""
    },
]


def load_cleaned_articles(source: str = None) -> List[Dict[str, str]]:
    """
    Load cleaned legal articles from the clean directory.

    Args:
        source: Specific source to load ('vbpl', 'moj', 'luatvietnam', 'toaan') or None for all

    Returns:
        List of dicts with 'source', 'filename', and 'content' keys
    """
    articles = []
    sources = [source] if source else ['vbpl', 'moj', 'luatvietnam', 'toaan']

    for src in sources:
        src_dir = CLEAN_DIR / src
        if not src_dir.exists():
            continue

        for filepath in src_dir.glob('*.txt'):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read().strip()

                if len(content) > 100:  # Skip very short files
                    articles.append({
                        'source': src,
                        'filename': filepath.stem,
                        'content': content
                    })
            except Exception as e:
                logger.warning(f"Error reading {filepath}: {e}")

    logger.info(f"Loaded {len(articles)} cleaned articles")
    return articles


def extract_articles_from_text(text: str) -> List[str]:
    """
    Extract individual articles (Điều) from legal text.

    Args:
        text: Full legal document text

    Returns:
        List of individual article strings
    """
    # Pattern for article headers
    article_pattern = r'^(Điều\s+\d+[.:]?\s*[^\n]*)'

    lines = text.split('\n')
    articles = []
    current_article = []
    in_article = False

    for line in lines:
        if re.match(article_pattern, line.strip(), re.IGNORECASE):
            # Save previous article
            if current_article:
                article_text = '\n'.join(current_article).strip()
                if len(article_text) > 50:
                    articles.append(article_text)

            # Start new article
            current_article = [line]
            in_article = True
        elif in_article:
            current_article.append(line)

    # Save last article
    if current_article:
        article_text = '\n'.join(current_article).strip()
        if len(article_text) > 50:
            articles.append(article_text)

    return articles


def generate_summarization_examples(articles: List[Dict], max_examples: int = 20) -> List[Dict]:
    """
    Generate summarization examples from cleaned legal articles.

    Args:
        articles: List of article dicts from load_cleaned_articles()
        max_examples: Maximum number of examples to generate

    Returns:
        List of instruction dataset examples
    """
    examples = []

    for article_doc in articles:
        # Extract individual Điều from the document
        extracted = extract_articles_from_text(article_doc['content'])

        for article_text in extracted:
            # Skip very long or very short articles
            if len(article_text) < 100 or len(article_text) > 2000:
                continue

            # Create a simple summarization prompt
            # (In production, you'd want actual summaries - here we create placeholders)
            example = {
                "instruction": "Tóm tắt nội dung pháp lý sau:",
                "input": article_text[:1500],  # Truncate if too long
                "output": f"[Cần tóm tắt nội dung điều luật trên thành 1-3 câu ngắn gọn, dễ hiểu]"
            }
            examples.append(example)

            if len(examples) >= max_examples:
                break

        if len(examples) >= max_examples:
            break

    return examples


def generate_qa_from_templates() -> List[Dict]:
    """
    Generate additional QA examples using templates and variation.

    Returns:
        List of QA instruction examples
    """
    # Additional QA templates that can be varied
    qa_templates = [
        {
            "topic": "hợp đồng",
            "questions": [
                "Hợp đồng dân sự có hiệu lực từ thời điểm nào?",
                "Khi nào hợp đồng được coi là vô hiệu?",
                "Các hình thức giao kết hợp đồng theo quy định pháp luật?",
            ]
        },
        {
            "topic": "lao động",
            "questions": [
                "Thời gian làm việc tối đa trong một ngày là bao nhiêu giờ?",
                "Người lao động có quyền đơn phương chấm dứt hợp đồng khi nào?",
                "Quy định về làm thêm giờ như thế nào?",
            ]
        },
        {
            "topic": "doanh nghiệp",
            "questions": [
                "Các loại hình doanh nghiệp theo Luật Doanh nghiệp 2020?",
                "Điều kiện thành lập công ty TNHH một thành viên?",
                "Vốn điều lệ tối thiểu để thành lập công ty là bao nhiêu?",
            ]
        }
    ]

    # Note: In production, these would need proper answers
    # For now, we rely on the seed examples
    return []


def generate_qa_from_articles(articles: List[Dict], max_examples: int = 50) -> List[Dict]:
    """
    Generate QA examples by extracting key information from legal articles.

    Creates instruction-tuning examples where:
    - instruction: Question about the document's content
    - input: Context from the document
    - output: Answer extracted from the document

    Args:
        articles: List of article dicts with 'content', 'source', 'filename'
        max_examples: Maximum number of examples to generate

    Returns:
        List of QA instruction examples
    """
    examples = []

    # Question templates based on document content patterns
    qa_patterns = [
        {
            "trigger": "Điều 1",
            "instruction": "Theo văn bản pháp luật dưới đây, Điều 1 quy định nội dung gì?",
        },
        {
            "trigger": "quyền",
            "instruction": "Văn bản này quy định những quyền gì? Liệt kê các quyền chính được đề cập.",
        },
        {
            "trigger": "nghĩa vụ",
            "instruction": "Theo văn bản pháp luật này, các nghĩa vụ được quy định bao gồm những gì?",
        },
        {
            "trigger": "điều kiện",
            "instruction": "Văn bản này quy định những điều kiện gì? Tóm tắt các điều kiện chính.",
        },
        {
            "trigger": "thủ tục",
            "instruction": "Thủ tục được quy định trong văn bản này bao gồm những bước nào?",
        },
        {
            "trigger": "xử phạt",
            "instruction": "Các hình thức xử phạt được quy định trong văn bản này là gì?",
        },
        {
            "trigger": "BÊN A",
            "instruction": "Đây là mẫu hợp đồng gì? Các bên trong hợp đồng có những quyền và nghĩa vụ gì?",
        },
        {
            "trigger": "Căn cứ",
            "instruction": "Văn bản này được ban hành dựa trên những căn cứ pháp lý nào?",
        },
    ]

    random.shuffle(articles)

    for article in articles:
        if len(examples) >= max_examples:
            break

        content = article['content']
        if len(content) < 500:
            continue

        # Find matching patterns and generate questions
        for pattern in qa_patterns:
            if pattern['trigger'] in content and len(examples) < max_examples:
                # Extract relevant section (up to 2000 chars for context)
                excerpt = content[:2000]

                # Generate answer by extracting key points
                answer = generate_answer_from_content(content, pattern['trigger'])

                if answer and len(answer) > 100:
                    examples.append({
                        "instruction": pattern['instruction'],
                        "input": excerpt + ("..." if len(content) > 2000 else ""),
                        "output": answer,
                    })
                    break  # One example per article

    return examples


def generate_answer_from_content(content: str, trigger: str) -> str:
    """
    Generate an answer by extracting relevant information from content.

    Args:
        content: Full document content
        trigger: The keyword that triggered this extraction

    Returns:
        Extracted answer text
    """
    lines = content.split('\n')

    # Find the trigger and extract surrounding context
    relevant_lines = []
    in_section = False

    for i, line in enumerate(lines):
        if trigger in line:
            in_section = True
            relevant_lines.append(line)
        elif in_section:
            if line.strip():
                relevant_lines.append(line)
            # Stop after collecting ~10 lines or hitting a new section
            if len(relevant_lines) > 10 or (line.startswith('Điều') and 'Điều 1' not in line):
                break

    if not relevant_lines:
        return ""

    answer = '\n'.join(relevant_lines[:10])

    # Clean up and format
    if len(answer) > 1500:
        answer = answer[:1500] + "..."

    return answer.strip()


def write_jsonl(examples: List[Dict], output_path: Path) -> None:
    """
    Write examples to JSONL file.

    Args:
        examples: List of example dicts
        output_path: Path to output file
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        for example in examples:
            # Ensure all required fields exist
            record = {
                "instruction": example.get("instruction", ""),
                "input": example.get("input", ""),
                "output": example.get("output", "")
            }
            f.write(json.dumps(record, ensure_ascii=False) + '\n')

    logger.info(f"Wrote {len(examples)} examples to {output_path}")


def main():
    """Main entry point for dataset builder."""
    logger.info("Building Vietnamese Legal Instruction Dataset")

    all_examples = []

    # 1. Add all hand-crafted seed examples (high quality)
    logger.info("Adding seed Legal QA examples...")
    all_examples.extend(SEED_LEGAL_QA)

    logger.info("Adding seed Summarization examples...")
    all_examples.extend(SEED_SUMMARIZATION)

    logger.info("Adding seed Reasoning examples...")
    all_examples.extend(SEED_REASONING)

    logger.info("Adding seed Contract Generation examples...")
    all_examples.extend(SEED_CONTRACT_GENERATION)

    logger.info(f"Total seed examples: {len(all_examples)}")

    # 2. Generate additional examples from cleaned documents
    logger.info("Loading cleaned articles for additional examples...")
    articles = load_cleaned_articles()

    if articles:
        logger.info(f"Loaded {len(articles)} cleaned articles")

        # Generate summarization examples from actual documents - USE ALL DOCS
        summarization_examples = generate_summarization_examples(articles, max_examples=50000)
        all_examples.extend(summarization_examples)
        logger.info(f"Added {len(summarization_examples)} summarization examples from documents")

        # Generate additional QA examples from documents - USE ALL DOCS
        qa_from_docs = generate_qa_from_articles(articles, max_examples=20000)
        all_examples.extend(qa_from_docs)
        logger.info(f"Added {len(qa_from_docs)} QA examples from documents")

    # 3. Shuffle to mix example types
    random.seed(42)  # Reproducibility
    random.shuffle(all_examples)

    # 4. Write to JSONL
    write_jsonl(all_examples, OUTPUT_FILE)

    # 5. Print summary
    logger.info("=" * 50)
    logger.info("Dataset Generation Complete!")
    logger.info(f"Total examples: {len(all_examples)}")
    logger.info(f"Output file: {OUTPUT_FILE}")
    logger.info("=" * 50)

    # Print example type breakdown
    qa_count = len([e for e in all_examples if e['input'] == ''])
    summary_count = len([e for e in all_examples if 'Tóm tắt' in e['instruction']])
    reasoning_count = len([e for e in all_examples if 'tình huống' in e['instruction'].lower() or 'trường hợp' in e['instruction'].lower()])
    contract_count = len([e for e in all_examples if 'Soạn thảo' in e['instruction']])

    logger.info(f"Breakdown:")
    logger.info(f"  - Legal QA (no input): ~{qa_count}")
    logger.info(f"  - Summarization: ~{summary_count}")
    logger.info(f"  - Reasoning scenarios: ~{reasoning_count}")
    logger.info(f"  - Contract generation: ~{contract_count}")


if __name__ == "__main__":
    main()
