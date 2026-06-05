/**
 * Main application logic for Job Matching System
 * Includes Mock Auth and Routing
 */

const I18N_TEXT = {
    vi: {
        'Home': 'Trang chủ',
        'Scan CV': 'Quét CV',
        'Tools': 'Công cụ',
        'Job Matches': 'Việc làm phù hợp',
        'Knowledge Graph': 'Sơ đồ tri thức',
        'My Skills': 'Kỹ năng của tôi',
        'DB Stats': 'Thống kê dữ liệu',
        'Mock Interview': 'Phỏng vấn thử',
        'Salary Estimate': 'Ước tính lương',
        'Dashboard': 'Bảng điều khiển',
        'Builder': 'Tạo CV',
        'Search': 'Tìm kiếm',
        'Log In': 'Đăng nhập',
        'Sign Up': 'Đăng ký',
        'Settings': 'Cài đặt',
        'Log Out': 'Đăng xuất',
        'Toggle Dark Mode': 'Bật/tắt chế độ tối',
        'Language': 'Ngôn ngữ',
        'English': 'Tiếng Anh',
        'Vietnamese': 'Tiếng Việt',
        'AI-Powered Career Assistant': 'Trợ lý nghề nghiệp AI',
        'Unlock Your True': 'Mở khóa',
        'Career Potential': 'tiềm năng nghề nghiệp của bạn',
        'Unlock Your True Career Potential': 'Mở khóa tiềm năng nghề nghiệp của bạn',
        'Stop guessing. Let our Knowledge Graph analyze your CV and match you with the perfect opportunities instantly.': 'Ngừng phỏng đoán. Hãy để Sơ đồ tri thức phân tích CV và ghép bạn với cơ hội phù hợp ngay lập tức.',
        'Analyze CV': 'Phân tích CV',
        'Build CV': 'Tạo CV',
        'High Match': 'Mức phù hợp cao',
        'Skill Gap': 'Khoảng trống kỹ năng',
        'Identified': 'Đã xác định',
        'Senior Dev': 'Lập trình viên cao cấp',
        'Recommended': 'Được đề xuất',
        'AI-Powered Analysis': 'Phân tích bằng AI',
        'Our advanced algorithms scan your resume against thousands of job descriptions to find your perfect fit.': 'Thuật toán nâng cao quét CV của bạn với hàng nghìn mô tả công việc để tìm lựa chọn phù hợp nhất.',
        'Skill Gap Detection': 'Phát hiện khoảng trống kỹ năng',
        'Identify missing skills that are holding you back and get personalized recommendations to bridge the gap.': 'Xác định các kỹ năng còn thiếu đang cản trở bạn và nhận đề xuất cá nhân hóa để cải thiện.',
        'Smart CV Builder': 'Trình tạo CV thông minh',
        'Create professional, ATS-friendly resumes in minutes with our drag-and-drop builder and proven templates.': 'Tạo CV chuyên nghiệp, thân thiện ATS trong vài phút với trình kéo thả và mẫu đã được kiểm chứng.',
        'Simple Process': 'Quy trình đơn giản',
        'How It Works': 'Cách hoạt động',
        'Upload CV': 'Tải CV lên',
        'Upload your PDF resume': 'Tải lên CV PDF của bạn',
        'AI Analysis': 'Phân tích AI',
        'We extract & match skills': 'Chúng tôi trích xuất và đối sánh kỹ năng',
        'Get Results': 'Nhận kết quả',
        'View matches & gaps': 'Xem việc phù hợp và khoảng trống',
        'Featured Opportunities': 'Cơ hội nổi bật',
        'View All': 'Xem tất cả',
        'View All ->': 'Xem tất cả ->',
        'Loading...': 'Đang tải...',
        'Loading opportunities...': 'Đang tải cơ hội...',
        'No jobs available at the moment.': 'Hiện chưa có việc làm.',
        'Failed to load jobs. Please try refreshing the page.': 'Không tải được việc làm. Vui lòng làm mới trang.',
        'Apply': 'Ứng tuyển',
        'Ready to find your dream job?': 'Sẵn sàng tìm công việc mơ ước?',
        'Join thousands of professionals who have advanced their careers with us.': 'Tham gia cùng hàng nghìn chuyên gia đã phát triển sự nghiệp với chúng tôi.',
        'Get Started Now': 'Bắt đầu ngay',
        'Ready to start?': 'Sẵn sàng bắt đầu?',
        'Scan Your CV': 'Quét CV của bạn',
        'Upload your CV to unlock detailed insights and job matches.': 'Tải CV lên để mở khóa phân tích chi tiết và việc làm phù hợp.',
        'Drop your PDF here': 'Thả file PDF tại đây',
        'Supports PDF up to 100MB': 'Hỗ trợ PDF tối đa 100MB',
        'Analyze Profile': 'Phân tích hồ sơ',
        'Loading your personalized job matches...': 'Đang tải các việc làm phù hợp cá nhân hóa...',
        'Tip: Upload a CV first to see AI-powered recommendations': 'Gợi ý: Tải CV lên trước để xem đề xuất bằng AI',
        'Search AI jobs by title, skills, or location...': 'Tìm việc AI theo chức danh, kỹ năng hoặc địa điểm...',
        'Filters': 'Bộ lọc',
        'Reset': 'Đặt lại',
        'Location': 'Địa điểm',
        'All Locations': 'Tất cả địa điểm',
        'Remote': 'Từ xa',
        'Ho Chi Minh City': 'TP. Hồ Chí Minh',
        'Da Nang': 'Đà Nẵng',
        'Hanoi': 'Hà Nội',
        'Experience Level': 'Cấp độ kinh nghiệm',
        'Intern / Fresher': 'Thực tập sinh / Fresher',
        'Junior (1-3 yrs)': 'Junior (1-3 năm)',
        'Senior / Expert': 'Senior / Chuyên gia',
        'Lead / Manager': 'Trưởng nhóm / Quản lý',
        'Job Type': 'Loại công việc',
        'Full-time': 'Toàn thời gian',
        'Part-time': 'Bán thời gian',
        'Contract / Freelance': 'Hợp đồng / Freelance',
        'Salary Range': 'Khoảng lương',
        'Apply Filters': 'Áp dụng bộ lọc',
        'Latest Opportunities': 'Cơ hội mới nhất',
        '(0 results)': '(0 kết quả)',
        'Sort by: Newest': 'Sắp xếp: Mới nhất',
        'Newest': 'Mới nhất',
        'Relevance': 'Liên quan',
        'Salary (High to Low)': 'Lương (cao đến thấp)',
        'Load More Jobs': 'Tải thêm việc làm',
        'Searching the database...': 'Đang tìm trong cơ sở dữ liệu...',
        'Search service is still initializing. Please wait...': 'Dịch vụ tìm kiếm đang khởi tạo. Vui lòng chờ...',
        'Details': 'Chi tiết',
        'Track': 'Theo dõi',
        'Top AI Recommendations': 'Đề xuất AI hàng đầu',
        'Upload New CV': 'Tải CV mới',
        'Scan CV Now': 'Quét CV ngay',
        'Recommended for your role': 'Được đề xuất cho vai trò của bạn',
        'Suggested': 'Gợi ý',
        'Upload a CV to see your skill profile': 'Tải CV lên để xem hồ sơ kỹ năng',
        'No recent activity': 'Chưa có hoạt động gần đây',
        'No Skills Profile Yet': 'Chưa có hồ sơ kỹ năng',
        'Upload and analyze your CV to unlock your personalized skills profile with AI-powered insights.': 'Tải lên và phân tích CV để mở khóa hồ sơ kỹ năng cá nhân hóa với phân tích bằng AI.',
        'Upload Your CV': 'Tải CV của bạn lên',
        'AI Professional Profile': 'Hồ sơ chuyên nghiệp AI',
        'Total Skills': 'Tổng kỹ năng',
        'Core Skills': 'Kỹ năng cốt lõi',
        'Avg. Confidence': 'Độ tin cậy TB',
        'Supporting': 'Bổ trợ',
        'View Matched Jobs': 'Xem việc phù hợp',
        'Re-upload CV': 'Tải lại CV',
        'Confidence Distribution': 'Phân bố độ tin cậy',
        'Supporting Skills': 'Kỹ năng bổ trợ',
        'Growth Suggestions': 'Gợi ý phát triển',
        'No core skills detected yet.': 'Chưa phát hiện kỹ năng cốt lõi.',
        'No supporting skills detected yet.': 'Chưa phát hiện kỹ năng bổ trợ.',
        'Failed to Load': 'Tải thất bại',
        'There was an error loading your skills profile. Please try refreshing the page.': 'Có lỗi khi tải hồ sơ kỹ năng. Vui lòng làm mới trang.',
        'Retry': 'Thử lại',
        'Job Not Found': 'Không tìm thấy việc làm',
        "The job listing you are looking for might have expired or doesn't exist.": 'Tin tuyển dụng bạn đang tìm có thể đã hết hạn hoặc không tồn tại.',
        'Back to Listings': 'Quay lại danh sách',
        'Back to results': 'Quay lại kết quả',
        'AI Matched Role': 'Vai trò AI đã đối sánh',
        'Apply Now': 'Ứng tuyển ngay',
        'Job Details': 'Chi tiết công việc',
        'Description': 'Mô tả',
        'Requirements': 'Yêu cầu',
        'Benefits': 'Quyền lợi',
        'Full details are available on the application page.': 'Thông tin đầy đủ có trên trang ứng tuyển.',
        'AI Assessment': 'Đánh giá AI',
        'Matching Confidence': 'Độ tin cậy phù hợp',
        'AI Insight': 'Nhận định AI',
        'Ollama Explanation': 'Giải thích bằng Ollama',
        'Generate': 'Tạo',
        'Use your local Ollama model to generate a Vietnamese explanation from the real score breakdown and skill gaps.': 'Dùng model Ollama trên máy để tạo giải thích tiếng Việt từ điểm thành phần và khoảng trống kỹ năng thực tế.',
        'Skill Coverage': 'Độ phủ kỹ năng',
        'Score Breakdown': 'Phân rã điểm',
        'Skill': 'Kỹ năng',
        'Text': 'Nội dung',
        'Role': 'Vai trò',
        'Experience': 'Kinh nghiệm',
        'Salary': 'Lương',
        'Matched Skills': 'Kỹ năng phù hợp',
        'Missing Skills': 'Kỹ năng còn thiếu',
        'Save to My Tracker': 'Lưu vào trình theo dõi',
        'Grow Your Profile': 'Phát triển hồ sơ',
        'Week': 'Tuần',
        'Project:': 'Dự án:',
        'Saving...': 'Đang lưu...',
        'Saved!': 'Đã lưu!',
        'Job successfully added to your tracker!': 'Đã thêm việc làm vào trình theo dõi!',
        'Error saving job': 'Lỗi khi lưu việc làm',
        'Generating explanation...': 'Đang tạo giải thích...',
        'Failed to generate explanation': 'Không tạo được giải thích',
        'Fallback explanation': 'Giải thích dự phòng',
        'Translating job posting...': 'Đang dịch nội dung tuyển dụng...',
        'Could not translate this job posting. Showing original content.': 'Không dịch được tin tuyển dụng này. Đang hiển thị nội dung gốc.',
        'Translation unavailable': 'Chưa thể dịch nội dung',
        'Recommended Course': 'Khóa học đề xuất',
        'Application Tracker': 'Theo dõi ứng tuyển',
        'Track New Application': 'Theo dõi ứng tuyển mới',
        'Application Details': 'Chi tiết ứng tuyển',
        'Add to Tracker': 'Thêm vào theo dõi',
        'CV Analyzed': 'CV đã phân tích',
        'Upload and scan your CV to extract your skill profile.': 'Tải lên và quét CV để trích xuất hồ sơ kỹ năng.',
        'Failed to load skills. Please try again.': 'Không tải được kỹ năng. Vui lòng thử lại.',
        'Upload and scan your CV to see personalized statistics.': 'Tải lên và quét CV để xem thống kê cá nhân hóa.',
        'Analyze your CV first to use auto-fill.': 'Hãy phân tích CV trước để dùng tự động điền.',
        'Welcome back!': 'Chào mừng trở lại!',
        'Logged in successfully.': 'Đăng nhập thành công.',
        'Login Failed': 'Đăng nhập thất bại',
        'Error': 'Lỗi',
        'Connection failed': 'Kết nối thất bại',
        'Passwords do not match': 'Mật khẩu không khớp',
        'Account Created!': 'Đã tạo tài khoản!',
        'Registration Failed': 'Đăng ký thất bại',
        'Logging out': 'Đang đăng xuất',
        'See you next time!': 'Hẹn gặp lại!',
        'Knowledge Graph is initializing... Please wait.': 'Sơ đồ tri thức đang khởi tạo... Vui lòng chờ.',
        'System Ready': 'Hệ thống sẵn sàng',
        'Are you sure you want to remove this from your tracker?': 'Bạn có chắc muốn xóa mục này khỏi trình theo dõi?',
        'Removed': 'Đã xóa',
        'Application removed from tracker': 'Đã xóa ứng tuyển khỏi trình theo dõi',
        'Failed to delete item from server': 'Không xóa được mục trên máy chủ',
        'Failed to add application': 'Không thêm được ứng tuyển',
        'Failed to save job': 'Không lưu được việc làm',
        'Failed to load more jobs': 'Không tải thêm được việc làm',
        'Processing Intelligence...': 'Đang xử lý thông minh...',
        'Welcome Back': 'Chào mừng trở lại',
        'Email address': 'Địa chỉ email',
        'Password': 'Mật khẩu',
        'Forgot password?': 'Quên mật khẩu?',
        "Don't have an account?": 'Chưa có tài khoản?',
        'Reset Password (Demo)': 'Đặt lại mật khẩu (Demo)',
        'Generate Reset Token': 'Tạo mã đặt lại',
        'I already have a token': 'Tôi đã có mã',
        'Set New Password': 'Đặt mật khẩu mới',
        'Reset token': 'Mã đặt lại',
        'New password (min 6 chars)': 'Mật khẩu mới (tối thiểu 6 ký tự)',
        'Reset Password': 'Đặt lại mật khẩu',
        'Create Account': 'Tạo tài khoản',
        'Full Name': 'Họ và tên',
        'Confirm Password': 'Xác nhận mật khẩu',
        'Already have an account?': 'Đã có tài khoản?',
        'Close': 'Đóng',
        'Total Matches': 'Tổng việc phù hợp',
        '0% from last week': '0% so với tuần trước',
        'CVs Scanned': 'CV đã quét',
        'All optimized': 'Tất cả đã tối ưu',
        'Applications': 'Ứng tuyển',
        'Active tracker': 'Đang theo dõi',
        'Interview Rate': 'Tỷ lệ phỏng vấn',
        'Add New': 'Thêm mới',
        'Saved': 'Đã lưu',
        'Applied': 'Đã ứng tuyển',
        'Interview': 'Phỏng vấn',
        'Offer': 'Đề nghị',
        'Skill Profile': 'Hồ sơ kỹ năng',
        'View Detailed Profile': 'Xem hồ sơ chi tiết',
        'Recent Activity': 'Hoạt động gần đây',
        '2 hours ago': '2 giờ trước',
        'Job Title': 'Chức danh',
        'e.g. Senior AI Engineer': 'VD: Kỹ sư AI cấp cao',
        'Company': 'Công ty',
        'e.g. Google': 'VD: Google',
        'Job URL (Optional)': 'URL việc làm (tùy chọn)',
        'e.g. Remote': 'VD: Từ xa',
        'Status': 'Trạng thái',
        'AI Interviewer': 'Người phỏng vấn AI',
        'Job Fit Assessment': 'Đánh giá mức phù hợp',
        'Current Role Analysis': 'Phân tích vai trò hiện tại',
        'Analyze CV first': 'Hãy phân tích CV trước',
        'Go to Scan CV': 'Đi đến Quét CV',
        'Live Session': 'Phiên trực tiếp',
        'Progress': 'Tiến độ',
        'Questions Answered': 'Câu hỏi đã trả lời',
        'Detected Skills': 'Kỹ năng phát hiện',
        'End Session': 'Kết thúc phiên',
        'Save Transcript': 'Lưu bản ghi',
        'Ready for your mock interview?': 'Sẵn sàng cho buổi phỏng vấn thử?',
        'The AI will ask you questions based on your CV and the target job description.': 'AI sẽ hỏi bạn dựa trên CV và mô tả công việc mục tiêu.',
        'Click a topic to practice, or press Start Interview': 'Chọn chủ đề để luyện tập hoặc bấm Bắt đầu phỏng vấn',
        'Self Introduction': 'Giới thiệu bản thân',
        'Skill Deep-Dive': 'Đào sâu kỹ năng',
        'Multi-Skill Integration': 'Kết hợp nhiều kỹ năng',
        'Behavioral (STAR)': 'Hành vi (STAR)',
        'Technical Design': 'Thiết kế kỹ thuật',
        'Teamwork': 'Làm việc nhóm',
        'Growth Areas': 'Điểm cần phát triển',
        'Motivation': 'Động lực',
        'Leadership': 'Lãnh đạo',
        'Q&A': 'Hỏi đáp',
        'Start Interview': 'Bắt đầu phỏng vấn',
        'Type your answer...': 'Nhập câu trả lời...',
        'Interview Assessment': 'Đánh giá phỏng vấn',
        'Overall Score': 'Điểm tổng thể',
        'Dimensions': 'Tiêu chí',
        'Expert': 'Chuyên gia',
        'Professional Summary': 'Tóm tắt chuyên môn',
        'Demonstrated Strengths': 'Điểm mạnh thể hiện',
        'key topics were covered in this session.': 'chủ đề chính đã được đề cập trong phiên này.',
        'Download Transcript': 'Tải bản ghi',
        'Salary Estimator': 'Ước tính lương',
        'Auto-fill from CV': 'Tự điền từ CV',
        'Job Role': 'Vai trò công việc',
        'Software Engineer': 'Kỹ sư phần mềm',
        'Data Scientist': 'Nhà khoa học dữ liệu',
        'Product Manager': 'Quản lý sản phẩm',
        'UX Designer': 'Nhà thiết kế UX',
        'DevOps Engineer': 'Kỹ sư DevOps',
        'Years of Experience': 'Số năm kinh nghiệm',
        '2 years': '2 năm',
        'Key Skills (Select top 3)': 'Kỹ năng chính (chọn tối đa 3)',
        'Calculate Estimate': 'Tính ước tính',
        'Ready to find out your worth?': 'Sẵn sàng biết giá trị của bạn?',
        'Fill in the details to get an AI-powered salary estimate.': 'Điền thông tin để nhận ước tính lương bằng AI.',
        'Market Valuation Report': 'Báo cáo định giá thị trường',
        'Estimated Monthly Range (USD)': 'Khoảng lương tháng ước tính (USD)',
        'Market Position': 'Vị thế thị trường',
        'Top 15%': 'Top 15%',
        'Demand Score': 'Điểm nhu cầu',
        'High': 'Cao',
        'Find High-Value Openings': 'Tìm việc giá trị cao',
        '* Estimates based on current local market data': '* Ước tính dựa trên dữ liệu thị trường địa phương hiện tại'
    }
};

const DEFAULT_LANGUAGE = 'en';

function normalizeI18nText(value) {
    return (value || '').replace(/\s+/g, ' ').trim();
}

function getCurrentLanguage() {
    return localStorage.getItem('language') || DEFAULT_LANGUAGE;
}

function t(key) {
    const lang = getCurrentLanguage();
    if (lang === DEFAULT_LANGUAGE) return key;
    return I18N_TEXT[lang]?.[normalizeI18nText(key)] || key;
}

function translateNodeText(node, lang) {
    if (lang === DEFAULT_LANGUAGE) return;
    const original = normalizeI18nText(node.textContent);
    const resultCount = original.match(/^\((\d+) results\)$/);
    if (lang === 'vi' && resultCount) {
        node.textContent = `(${resultCount[1]} kết quả)`;
        return;
    }
    const years = original.match(/^(\d+) years$/);
    if (lang === 'vi' && years) {
        node.textContent = `${years[1]} năm`;
        return;
    }
    const week = original.match(/^Week (\d+)$/);
    if (lang === 'vi' && week) {
        node.textContent = `Tuần ${week[1]}`;
        return;
    }
    const roadmap = original.match(/^Current match (\d+)%, expected (\d+)% after closing key gaps\.$/);
    if (lang === 'vi' && roadmap) {
        node.textContent = `Mức phù hợp hiện tại ${roadmap[1]}%, dự kiến ${roadmap[2]}% sau khi bổ sung các kỹ năng còn thiếu.`;
        return;
    }
    if (lang === 'vi') {
        const oldInsight = original.match(/^You have a good foundation for this role, though some gaps exist\. Your expertise in (.+?) is a key asset here\. Highlight your adaptability and willingness to learn missing requirements\.$/);
        if (oldInsight) {
            node.textContent = `Bạn có nền tảng phù hợp cho vị trí này, nhưng vẫn còn một số khoảng trống cần cải thiện. Kinh nghiệm với ${oldInsight[1]} là lợi thế quan trọng. Hãy nhấn mạnh khả năng thích nghi và tinh thần học thêm các yêu cầu còn thiếu.`;
            return;
        }
        const stretchInsight = original.match(/^This role might be a stretch, but your core skills are relevant\. Your expertise in (.+?) is a key asset here\. Highlight your adaptability and willingness to learn missing requirements\.$/);
        if (stretchInsight) {
            node.textContent = `Vị trí này có thể hơi thách thức, nhưng các kỹ năng cốt lõi của bạn vẫn có liên quan. Kinh nghiệm với ${stretchInsight[1]} là lợi thế quan trọng. Hãy nhấn mạnh khả năng thích nghi và tinh thần học thêm các yêu cầu còn thiếu.`;
            return;
        }
    }
    const translated = I18N_TEXT[lang]?.[original];
    if (translated) node.textContent = translated;
}

function applyTranslations(root = document) {
    const lang = getCurrentLanguage();
    document.documentElement.setAttribute('lang', lang);

    const selector = '[data-i18n], [placeholder], [title], [aria-label]';
    const attrKeys = {
        placeholder: 'i18nPlaceholder',
        title: 'i18nTitle',
        'aria-label': 'i18nAriaLabel'
    };
    root.querySelectorAll?.(selector).forEach(el => {
        if (el.dataset.i18n) {
            const key = el.dataset.i18n;
            el.textContent = lang === DEFAULT_LANGUAGE ? key : t(key);
        }
        ['placeholder', 'title', 'aria-label'].forEach(attr => {
            const current = el.getAttribute(attr);
            if (!current) return;
            const dataKey = attrKeys[attr];
            if (!el.dataset[dataKey]) {
                el.dataset[dataKey] = current;
            }
            const key = el.dataset[dataKey];
            el.setAttribute(attr, lang === DEFAULT_LANGUAGE ? key : t(key));
        });
    });

    const walker = document.createTreeWalker(root.body || root, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
            const parent = node.parentElement;
            if (!parent || ['SCRIPT', 'STYLE', 'TEXTAREA'].includes(parent.tagName)) {
                return NodeFilter.FILTER_REJECT;
            }
            return normalizeI18nText(node.textContent) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
        }
    });

    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(node => translateNodeText(node, lang));

    const selectorEl = document.getElementById('languageSelect');
    if (selectorEl) selectorEl.value = lang;
}

function setLanguage(lang) {
    localStorage.setItem('language', lang);
    window.location.reload();
}

document.addEventListener('DOMContentLoaded', () => {
    applyTranslations();
    const observer = new MutationObserver(mutations => {
        if (getCurrentLanguage() === DEFAULT_LANGUAGE) return;
        mutations.forEach(mutation => {
            mutation.addedNodes.forEach(node => {
                if (node.nodeType === Node.ELEMENT_NODE) applyTranslations(node);
                if (node.nodeType === Node.TEXT_NODE) translateNodeText(node, getCurrentLanguage());
            });
        });
    });
    observer.observe(document.body, { childList: true, subtree: true });
});

document.addEventListener('DOMContentLoaded', () => {
    setupUploadForm();
    setupSearch();
    checkSystemStatus(); // New initialization check
    if (document.getElementById('chat-messages')) {
        loadInterviewSessionList();
        loadLatestInterviewSession();
    }
    
    // Check if we are on dashboard page
    if (document.getElementById('kanban-board')) {
        loadDashboardData();
    } else {
        loadDashboardMockData();
    }

    // Check local storage for auth state
    if (localStorage.getItem('isLoggedIn') === 'true') {
        setAuthState(true);
    }

    // Init Theme
    initTheme();

    // Init CV
    updateCV();

    // Global Track Button Listener (Event Delegation)
    document.addEventListener('click', async e => {
        const trackBtn = e.target.closest('.track-btn');
        if (trackBtn) {
            e.preventDefault();
            const { id, title, company, loc, url } = trackBtn.dataset;
            trackJob(id, title, company, loc, url);
        }
    });
});

/* --- Theme Logic --- */
function initTheme() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeIcon(savedTheme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';

    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    updateThemeIcon(newTheme);
}

function updateThemeIcon(theme) {
    const icon = document.querySelector('#themeToggle i');
    if (icon) {
        if (theme === 'dark') {
            icon.classList.remove('bi-moon-stars-fill');
            icon.classList.add('bi-sun-fill');
        } else {
            icon.classList.remove('bi-sun-fill');
            icon.classList.add('bi-moon-stars-fill');
        }
    }
}

/* --- CV Builder Logic --- */
function updateCV() {
    // Basic mapping of ID -> ID
    const fields = ['Name', 'Title', 'Email', 'Phone', 'Summary', 'ExpRole', 'ExpCompany', 'ExpDesc', 'EduSchool', 'EduMajor', 'Location'];

    fields.forEach(field => {
        const input = document.getElementById(`cv${field}`);
        const preview = document.getElementById(`prev${field}`);
        if (input && preview) {
            preview.textContent = input.value;
        }
    });

    // Handle Skills separately (render as badges)
    const skillsInput = document.getElementById('cvSkills');
    const skillsPreview = document.getElementById('prevSkills');
    if (skillsInput && skillsPreview) {
        const skills = skillsInput.value.split(',').map(s => s.trim()).filter(s => s);
        skillsPreview.innerHTML = skills.map(skill =>
            `<span class="badge rounded-pill px-3 py-2" style="background: rgba(102, 126, 234, 0.1); color: #667eea;">${skill}</span>`
        ).join('');
    }
}

/* --- Navigation & Routing --- */
/* --- Navigation & Routing --- */
// MPA Architecture: Routing is handled by Flask and standard links.
// We remove showTab and utilize DOMContentLoaded in respective templates.

/* --- Common UI Helpers --- */
// ...

// Inner Tabs Removed - now top level pages

/* --- Authentication Mock --- */
async function checkAuthStatus() {
    try {
        const response = await fetch('/api/auth-status');
        const data = await response.json();
        setAuthState(data.logged_in, data.user);
    } catch (e) {
        console.error("Auth status check failed", e);
        setAuthState(false);
    }
}

// Call check on load
document.addEventListener('DOMContentLoaded', checkAuthStatus);

async function handleLogin(e) {
    e.preventDefault();
    const form = e.target;
    const btn = form.querySelector('button[type="submit"]');
    const originalText = btn.innerHTML;
    
    // Convert FormData to JSON
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());

    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    btn.disabled = true;

    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        if (response.ok) {
            await checkAuthStatus();
            closeAuthModals();
            showToast('Welcome back!', result.message || 'Logged in successfully.', 'success');
            setTimeout(() => { window.location.href = '/dashboard'; }, 1000);
        } else {
            showToast('Login Failed', result.error, 'danger');
        }
    } catch (e) {
        showToast('Error', 'Connection failed', 'danger');
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const form = e.target;
    const btn = form.querySelector('button[type="submit"]');
    const originalText = btn.innerHTML;
    
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());

    // Basic validation
    if (data.password !== data.confirm_password) {
        showToast('Error', 'Passwords do not match', 'danger');
        return;
    }

    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    btn.disabled = true;

    try {
        const response = await fetch('/api/register', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        if (response.ok) {
            await checkAuthStatus();
            closeAuthModals();
            showToast('Account Created!', result.message, 'success');
            setTimeout(() => { window.location.href = '/dashboard'; }, 1000);
        } else {
            showToast('Registration Failed', result.error, 'danger');
        }
    } catch (e) {
        showToast('Error', 'Connection failed', 'danger');
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

function closeAuthModals() {
    const loginModalEl = document.getElementById('loginModal');
    const registerModalEl = document.getElementById('registerModal');
    if (loginModalEl) {
        const m = bootstrap.Modal.getInstance(loginModalEl);
        if (m) m.hide();
    }
    if (registerModalEl) {
        const m = bootstrap.Modal.getInstance(registerModalEl);
        if (m) m.hide();
    }
}

async function logout() {
    // Immediately update UI so user sees feedback
    setAuthState(false);
    localStorage.removeItem(INTERVIEW_LOCAL_SESSION_KEY);
    showToast('Logging out', 'See you next time!', 'info');

    try {
        await fetch('/api/logout', { method: 'POST' });
    } catch (e) {
        console.error("Logout API call failed", e);
    }
    // Always redirect regardless of API result
    window.location.href = '/';
}

function setAuthState(isLoggedIn, user = null) {
    const authButtons = document.getElementById('authButtons');
    const userProfile = document.getElementById('userProfile');

    if (!authButtons || !userProfile) return;

    if (isLoggedIn) {
        authButtons.classList.add('d-none');
        userProfile.classList.remove('d-none');
        // If there's an element to show user's name:
        const nameEl = userProfile.querySelector('.user-name-display');
        const avatarEl = userProfile.querySelector('.user-avatar-display');
        if (nameEl && user && user.name) {
             nameEl.textContent = user.name;
        }
        if (avatarEl && user && user.name) {
             // Lấy tối đa 2 chữ cái đầu làm avatar
             const initials = user.name.trim().split(/\s+/).map(n => n[0]).join('').substring(0, 2).toUpperCase();
             avatarEl.textContent = initials;
        }
    } else {
        authButtons.classList.remove('d-none');
        userProfile.classList.add('d-none');
    }
}

async function checkSystemStatus() {
    const uploadBtn = document.querySelector('#uploadForm button[type="submit"]');
    const statusMsg = document.createElement('div');
    statusMsg.id = 'system-status-msg';
    statusMsg.className = 'text-center small text-info mb-3';
    
    const form = document.getElementById('uploadForm');
    if (form && uploadBtn) {
        form.insertBefore(statusMsg, uploadBtn.parentElement);
        
        const check = async () => {
            try {
                const res = await fetch('/api/cv-full');
                const data = await res.json();
                if (data.initializing) {
                    uploadBtn.disabled = true;
                    statusMsg.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Knowledge Graph is initializing... Please wait.';
                    setTimeout(check, 3000);
                } else {
                    uploadBtn.disabled = false;
                    statusMsg.innerHTML = '<i class="bi bi-check-circle-fill me-1"></i> System Ready';
                    setTimeout(() => { if (statusMsg) statusMsg.remove(); }, 2000);
                }
            } catch (e) {
                setTimeout(check, 5000);
            }
        };
        check();
    }
}

/* --- Dashboard Kanban Data --- */
// Load from localStorage or use defaults
const DEFAULT_KANBAN = {
    saved: [],
    applied: [],
    interview: [],
    offer: []
};

let KANBAN_DATA = JSON.parse(localStorage.getItem('kanbanData')) || DEFAULT_KANBAN;

async function saveKanbanData() {
    // Sync with server and local storage
    localStorage.setItem('kanbanData', JSON.stringify(KANBAN_DATA));
    try {
        await fetch('/api/kanban/update', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(KANBAN_DATA)
        });
    } catch (e) {
        console.error('Failed to sync kanban to server:', e);
    }
}

async function loadDashboardData() {
    try {
        const response = await fetch('/api/dashboard');
        if (!response.ok) throw new Error('Server unreachable');
        const data = await response.json();
        
        // Always trust server data if we got a successful response
        // This handles both logged-in users and guests (who now have session storage)
        if (data.kanban) {
            KANBAN_DATA = data.kanban;
            localStorage.setItem('kanbanData', JSON.stringify(KANBAN_DATA));
        }
        
        const activities = data.activity || [];
        const stats = data.stats || {scans: 0, matches: 0};

        renderAllColumns();
        setupDragAndDrop();
        renderDashboardStats(stats);
        renderDashboardSkills();
        renderRecentActivity(activities);
    } catch (e) {
        console.error('Failed to load dashboard data:', e);
        // Fallback to local storage only on failure
        KANBAN_DATA = JSON.parse(localStorage.getItem('kanbanData')) || DEFAULT_KANBAN;
        renderAllColumns();
        setupDragAndDrop();
        renderDashboardStats();
        renderDashboardSkills();
    }
}

function renderDashboardStats(realStats = null) {
    const totalApps = KANBAN_DATA.saved.length + KANBAN_DATA.applied.length + KANBAN_DATA.interview.length + KANBAN_DATA.offer.length;
    const statEl = document.getElementById('total-apps-stat');
    if (statEl) statEl.textContent = totalApps;

    // Update interview rate
    const interviewCount = KANBAN_DATA.interview.length;
    const offerCount = KANBAN_DATA.offer.length;
    const appliedCount = KANBAN_DATA.applied.length;
    
    const interviewRateCount = interviewCount + offerCount;
    const totalWithApplied = appliedCount + interviewRateCount;
    const rate = totalWithApplied > 0 ? Math.round((interviewRateCount / totalWithApplied) * 100) : 0;

    const rateEl = document.getElementById('interview-rate-stat');
    if (rateEl) rateEl.textContent = rate + '%';

    // Update real stats if provided
    if (realStats) {
        const matchesEl = document.getElementById('total-matches-stat');
        const scansEl = document.getElementById('cv-scanned-stat');
        if (matchesEl) matchesEl.textContent = realStats.matches || 0;
        if (scansEl) scansEl.textContent = realStats.scans || 0;
    }
}

async function renderDashboardSkills() {
    const skillContainer = document.getElementById('dashboard-skills');
    if (!skillContainer) return;

    // Try to load real skills from API
    try {
        const response = await fetch('/user-skills');
        const skills = await response.json();
        const normalizedSkills = Array.isArray(skills) ? skills.map(s => ({
            name: s.name,
            probability: Number(s.probability || 0),
            is_core: Boolean(s.is_core),
            tag: s.tag || ''
        })) : [];

        if (normalizedSkills.length > 0) {
            // Take top 5 skills and format them
            const colors = ['primary', 'info', 'warning', 'success', 'danger'];
            const topSkills = normalizedSkills.slice(0, 5).map((s, i) => ({
                name: s.name,
                level: Math.round(s.probability * 100),
                color: colors[i % colors.length]
            }));

            skillContainer.innerHTML = topSkills.map(s => `
                <div class="mb-3">
                    <div class="d-flex justify-content-between small mb-1">
                        <span class="fw-bold">${s.name}</span>
                        <span class="text-muted">${s.level}%</span>
                    </div>
                    <div class="progress" style="height: 6px; background-color: rgba(0,0,0,0.05)">
                        <div class="progress-bar bg-${s.color}" style="width: ${s.level}%"></div>
                    </div>
                </div>
            `).join('');
            return;
        }
    } catch (e) {
        console.log('Using mock skills - no CV uploaded yet');
    }

    // Fallback to empty state with message
    skillContainer.innerHTML = `
        <div class="text-center py-3">
            <i class="bi bi-upload text-muted" style="font-size: 2rem;"></i>
            <p class="text-muted small mt-2 mb-0">Upload a CV to see your skill profile</p>
            <a href="/upload_page" class="btn btn-sm btn-outline-primary mt-2">Upload CV</a>
        </div>
    `;
}

function renderRecentActivity(activities = []) {
    const activityContainer = document.getElementById('recent-activity-list');
    if (!activityContainer) return;

    if (!activities || activities.length === 0) {
        activityContainer.innerHTML = '<div class="text-center py-4 text-muted small">No recent activity</div>';
        return;
    }

    activityContainer.innerHTML = activities.map(a => `
        <div class="activity-item">
            <div class="activity-icon bg-${a.color} bg-opacity-10 text-${a.color} rounded-circle d-flex align-items-center justify-content-center">
                <i class="bi ${a.icon} small"></i>
            </div>
            <div class="activity-copy">
                <div class="small fw-bold activity-title">${a.title}</div>
                <div class="text-muted extra-small activity-subtitle">${a.subtitle}</div>
                <div class="text-muted extra-small activity-time">${a.time}</div>
            </div>
        </div>
    `).join('');
}

function loadDashboardMockData() {
    renderAllColumns();
    renderDashboardStats();
    renderDashboardSkills();
    renderRecentActivity();
}


function renderAllColumns() {
    renderKanbanColumn('saved', 'col-saved');
    renderKanbanColumn('applied', 'col-applied');
    renderKanbanColumn('interview', 'col-interview');
    renderKanbanColumn('offer', 'col-offer');
}

function renderKanbanColumn(key, colId) {
    const col = document.getElementById(colId);
    if (!col) return;

    col.innerHTML = KANBAN_DATA[key].map(item => `
        <div class="card border-0 shadow-sm mb-3 kanban-card draggable" 
             draggable="true" 
             data-id="${item.id}" 
             data-origin="${key}"
             ondblclick="${item.job_id ? `window.location.href='/job-detail/${item.job_id}'` : `viewAppDetails('${key}', '${item.id}')`}"
             title="Double click to view details">
            <div class="card-body p-3">
                <div class="d-flex justify-content-between align-items-start mb-1">
                    <h6 class="fw-bold mb-0 text-truncate" style="max-width: 80%;">
                        ${item.job_id ? `<a href="/job-detail/${item.job_id}" class="text-decoration-none text-dark hover-primary">${item.title}</a>` : `<a href="javascript:void(0)" onclick="viewAppDetails('${key}', '${item.id}')" class="text-decoration-none text-dark hover-primary">${item.title}</a>`}
                    </h6>
                    <button class="btn btn-sm btn-link text-danger p-0 border-0" onclick="deleteKanbanItem('${key}', '${item.id}')" title="Remove">
                        <i class="bi bi-trash small"></i>
                    </button>
                </div>
                <div class="text-muted small mb-2">${item.company}</div>
                <div class="d-flex justify-content-between align-items-center">
                    <div class="d-flex gap-2 align-items-center">
                        <span class="badge bg-light text-dark border"><i class="bi bi-geo-alt me-1"></i>${item.loc}</span>
                        ${item.url ? `<a href="${item.url}" target="_blank" class="text-primary" title="Open Job Link"><i class="bi bi-box-arrow-up-right"></i></a>` : ''}
                    </div>
                    <small class="text-muted" style="font-size:0.7rem">${item.date}</small>
                </div>
            </div>
        </div>
    `).join('');

    const badge = col.parentElement.querySelector('.badge');
    if (badge) badge.textContent = KANBAN_DATA[key].length;
}

async function deleteKanbanItem(col, id) {
    if (!confirm('Are you sure you want to remove this from your tracker?')) return;
    
    try {
        const response = await fetch(`/api/kanban/delete/${col}/${id}`, { method: 'DELETE' });
        
        // Nếu server xóa thành công HOẶC server không tìm thấy (do là dữ liệu mẫu cũ), 
        // chúng ta vẫn xóa ở giao diện để người dùng không bị kẹt.
        if (response.ok || response.status === 404) {
            const index = KANBAN_DATA[col].findIndex(i => i.id === id);
            if (index > -1) {
                KANBAN_DATA[col].splice(index, 1);
                localStorage.setItem('kanbanData', JSON.stringify(KANBAN_DATA));
                renderAllColumns();
                renderDashboardStats();
                showToast('Removed', 'Application removed from tracker', 'info');
            }
        } else {
            throw new Error('Server error');
        }
    } catch (e) {
        console.error('Delete failed:', e);
        showToast('Error', 'Failed to delete item from server', 'danger');
    }
}

/* --- Drag & Drop Logic --- */
let draggedItem = null;

function setupDragAndDrop() {
    const board = document.getElementById('kanban-board');
    if (!board || board.dataset.dragInitialized === "true") return;

    // Use event delegation on the board container
    board.addEventListener('dragstart', e => {
        const draggable = e.target.closest('.draggable');
        if (draggable) {
            draggedItem = draggable;
            draggable.classList.add('opacity-50');
            // Store origin column for easier lookup
            e.dataTransfer.setData('text/plain', draggable.dataset.id);
        }
    });

    board.addEventListener('dragend', e => {
        const draggable = e.target.closest('.draggable');
        if (draggable) {
            draggedItem = null;
            draggable.classList.remove('opacity-50');
            // Clean up hover states
            document.querySelectorAll('.kanban-column').forEach(c => c.style.backgroundColor = '');
        }
    });

    board.addEventListener('dragover', e => {
        const col = e.target.closest('.kanban-column');
        if (col) {
            e.preventDefault();
            // Subtly highlight the column
            col.style.backgroundColor = 'rgba(0,0,0,0.02)';
        }
    });

    board.addEventListener('dragleave', e => {
        const col = e.target.closest('.kanban-column');
        if (col) {
            col.style.backgroundColor = '';
        }
    });

    board.addEventListener('drop', e => {
        const col = e.target.closest('.kanban-column');
        if (col && draggedItem) {
            e.preventDefault();
            col.style.backgroundColor = '';

            const originColKey = draggedItem.dataset.origin;
            const targetColId = col.id;
            const targetColKey = targetColId.replace('col-', '');
            const itemId = draggedItem.dataset.id;

            if (originColKey === targetColKey) return;

            // Move data in memory
            const itemIndex = KANBAN_DATA[originColKey].findIndex(i => String(i.id) === String(itemId));
            if (itemIndex > -1) {
                const [item] = KANBAN_DATA[originColKey].splice(itemIndex, 1);
                item.date = "Just now";
                KANBAN_DATA[targetColKey].unshift(item);

                // Re-render and save
                renderAllColumns();
                saveKanbanData();
                renderDashboardStats();
                
                // Refresh activity list if it moved to a significant status
                if (targetColKey === 'applied' || targetColKey === 'interview' || targetColKey === 'offer') {
                    // We could fetch again or just optimistic update, but fetch is safer to get server-side logged activity if we had it
                    // For now, let's just refresh the dashboard data to get the latest activities
                    setTimeout(loadDashboardData, 500); 
                }

                showToast('Moved', `Moved to ${targetColKey.toUpperCase()}`, 'success');
            }
        }
    });

    board.dataset.dragInitialized = "true";
    
    // Set min-height for columns to ensure they are drop targets even when empty
    document.querySelectorAll('.kanban-column').forEach(col => {
        col.style.minHeight = "300px";
    });
}
async function handleAddApp(e) {
    e.preventDefault();
    const title = document.getElementById('appTitle').value;
    const company = document.getElementById('appCompany').value;
    const loc = document.getElementById('appLocation').value;
    const url = document.getElementById('appUrl').value;
    const status = document.getElementById('appStatus').value;

    const btn = e.target.querySelector('button[type="submit"]');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Adding...';

    try {
        const response = await fetch('/api/kanban/add', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ title, company, loc, status, url })
        });
        const result = await response.json();
        
        if (result.success) {
            // Success - reload dashboard data
            await loadDashboardData();
            
            // Close modal
            const modal = bootstrap.Modal.getInstance(document.getElementById('addAppModal'));
            if (modal) modal.hide();
            e.target.reset();
            showToast('Added', 'Application added to tracker', 'success');
        }
    } catch (error) {
        console.error('Error adding app:', error);
        showToast('Error', 'Failed to add application', 'danger');
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Add to Tracker';
    }
}

async function trackJob(jobId, title, company, loc, url) {
    try {
        const response = await fetch('/api/kanban/add', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ job_id: jobId, title, company, loc, url, status: 'saved' })
        });
        const result = await response.json();
        if (result.success) {
            showToast('Saved', 'Job added to your tracker', 'success');
            // If we are on dashboard, reload
            if (document.getElementById('kanban-board')) {
                loadDashboardData();
            }
        } else {
            showToast('Error', result.error || 'Failed to save job', 'danger');
        }
    } catch (e) {
        showToast('Error', 'Connection failed', 'danger');
    }
}

function viewAppDetails(col, id) {
    const item = KANBAN_DATA[col].find(i => String(i.id) === String(id));
    if (!item) return;

    const content = document.getElementById('viewAppContent');
    if (!content) return;

    content.innerHTML = `
        <div class="mb-3">
            <label class="small text-muted fw-bold text-uppercase">Job Title</label>
            <div class="fw-bold fs-5">${item.title}</div>
        </div>
        <div class="mb-3">
            <label class="small text-muted fw-bold text-uppercase">Company</label>
            <div>${item.company}</div>
        </div>
        <div class="mb-3">
            <label class="small text-muted fw-bold text-uppercase">Location</label>
            <div><i class="bi bi-geo-alt me-1"></i>${item.loc}</div>
        </div>
        ${item.url ? `
        <div class="mb-3">
            <label class="small text-muted fw-bold text-uppercase">Job URL</label>
            <div><a href="${item.url}" target="_blank" class="text-truncate d-block">${item.url}</a></div>
        </div>` : ''}
        <div class="mt-4 pt-3 border-top d-flex justify-content-between align-items-center">
            <span class="small text-muted">Added on ${item.date}</span>
            <span class="badge bg-primary-soft text-primary text-uppercase">${col}</span>
        </div>
    `;

    const modal = new bootstrap.Modal(document.getElementById('viewAppModal'));
    modal.show();
}

/* --- Search Setup --- */
function setupSearch() {
    // Real data is loaded by handleJobSearch() via /api/search
    // No mock data injected here — avoids flash of fake content
}

/* --- Core Functionality (Upload etc) --- */
function setupUploadForm() {
    const form = document.getElementById('uploadForm');
    const fileInput = document.getElementById('pdfFile');
    const uploadArea = document.querySelector('.upload-area');
    const submitBtn = form ? form.querySelector('button[type="submit"]') : null;
    const inlineError = document.getElementById('uploadInlineError');
    const MAX_UPLOAD_SIZE = 100 * 1024 * 1024;

    if (!form || !fileInput) return;

    const setInlineError = (message) => {
        if (!inlineError) return;
        if (message) {
            inlineError.textContent = message;
            inlineError.classList.remove('d-none');
        } else {
            inlineError.textContent = '';
            inlineError.classList.add('d-none');
        }
    };

    const validatePDF = (file) => {
        if (!file) return 'Please select a PDF file.';
        const name = (file.name || '').toLowerCase();
        const type = (file.type || '').toLowerCase();
        if (!name.endsWith('.pdf') && type !== 'application/pdf') {
            return 'Only PDF files are allowed.';
        }
        if (file.size > MAX_UPLOAD_SIZE) {
            return 'File size must be 100MB or less.';
        }
        return '';
    };

    // Drag and drop events
    if (uploadArea) {
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            uploadArea.addEventListener(eventName, e => {
                e.preventDefault();
                e.stopPropagation();
            }, false);
        });

        uploadArea.addEventListener('dragover', () => uploadArea.classList.add('dragover'));
        uploadArea.addEventListener('dragleave', () => uploadArea.classList.remove('dragover'));

        uploadArea.addEventListener('drop', (e) => {
            uploadArea.classList.remove('dragover');
            const files = e.dataTransfer.files;
            fileInput.files = files;
            handleFiles(files);
        });

        uploadArea.addEventListener('click', () => fileInput.click());
        fileInput.addEventListener('change', () => handleFiles(fileInput.files));
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        setInlineError('');

        const selectedFile = fileInput.files[0];
        const validationError = validatePDF(selectedFile);
        if (validationError) {
            setInlineError(validationError);
            return;
        }

        const loader = document.getElementById('globalLoader');
        if (loader) loader.classList.add('active');
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.dataset.originalHtml = submitBtn.innerHTML;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Uploading...';
        }

        const formData = new FormData();
        formData.append('pdf_file', selectedFile);

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                // Update UI with results
                // showToast('Success', 'CV analysis complete!', 'success'); // Optional, redundant if we move fast

                // Move to results tab
                window.location.href = '/results-page';

                // Reload graph if needed
                // initializeGraph(true);
            } else {
                setInlineError(data.error || 'Upload failed');
            }
        } catch (error) {
            setInlineError(error.message || 'Upload failed');
        } finally {
            if (loader) loader.classList.remove('active');
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = submitBtn.dataset.originalHtml || submitBtn.innerHTML;
            }
        }
    });
}

function handleFiles(files) {
    const fileLabel = document.getElementById('fileNameDisplay');
    const inlineError = document.getElementById('uploadInlineError');
    const MAX_UPLOAD_SIZE = 100 * 1024 * 1024;
    if (files.length > 0 && fileLabel) {
        const file = files[0];
        const name = (file.name || '').toLowerCase();
        const type = (file.type || '').toLowerCase();
        if ((!name.endsWith('.pdf') && type !== 'application/pdf') || file.size > MAX_UPLOAD_SIZE) {
            fileLabel.style.display = 'none';
            if (inlineError) {
                inlineError.textContent = !name.endsWith('.pdf') && type !== 'application/pdf'
                    ? 'Only PDF files are allowed.'
                    : 'File size must be 100MB or less.';
                inlineError.classList.remove('d-none');
            }
            return;
        }
        if (inlineError) {
            inlineError.textContent = '';
            inlineError.classList.add('d-none');
        }
        fileLabel.textContent = file.name;
        fileLabel.style.display = 'inline-block';
    }
}

// Re-using existing load functions with minor tweaks for ID selectors
async function loadResults() {
    const container = document.getElementById('resultsListContainer'); // Changed ID in HTML
    if (!container) return; // Guard clause

    container.innerHTML = '<div class="text-center py-5"><div class="spinner-border text-primary" role="status"></div></div>';

    try {
        // Fetch both results and full CV data in parallel
        const [resultsRes, cvRes] = await Promise.all([
            fetch('/results?top_k=10'),
            fetch('/api/cv-full')
        ]);
        const results = resultsRes.ok ? await resultsRes.json() : [];
        const cvData = cvRes.ok ? await cvRes.json() : { active: false };

        let html = '';

        // ── CV Overview Section ──
        if (cvData.active) {
            html += `
            <div class="row g-4 justify-content-center mb-4">
                <div class="col-md-10">
                    <div class="card border-0 shadow-sm rounded-4 overflow-hidden">
                        <div class="card-header py-3 px-4 border-0" style="background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);">
                            <div class="d-flex justify-content-between align-items-center">
                                <h5 class="fw-bold text-white mb-0">
                                    <i class="bi bi-file-earmark-text me-2"></i>CV Scan Results
                                </h5>
                                <div class="d-flex gap-2 align-items-center">
                                    <span class="badge bg-white bg-opacity-75 text-dark">
                                        <i class="bi bi-file-pdf me-1"></i>${cvData.filename || 'CV'}
                                    </span>
                                    <span class="badge bg-white bg-opacity-75 text-dark">
                                        ${cvData.char_count.toLocaleString()} chars • ${cvData.line_count} lines
                                    </span>
                                </div>
                            </div>
                        </div>
                        <div class="card-body p-4">
                            <!-- Extracted Info Summary -->
                            <div class="row g-3 mb-4">
                                <div class="col-md-6">
                                    <h6 class="fw-bold text-muted text-uppercase small mb-3">
                                        <i class="bi bi-person-circle me-1"></i>Personal Info Detected
                                    </h6>
                                    <div class="d-flex flex-column gap-2">
                                        ${cvData.email ? `<div><i class="bi bi-envelope text-primary me-2"></i><strong>Email:</strong> ${cvData.email}</div>` : ''}
                                        ${cvData.phone ? `<div><i class="bi bi-phone text-success me-2"></i><strong>Phone:</strong> ${cvData.phone}</div>` : ''}
                                        ${cvData.role ? `<div><i class="bi bi-briefcase text-warning me-2"></i><strong>Role:</strong> ${cvData.role}</div>` : ''}
                                        ${cvData.city ? `<div><i class="bi bi-geo-alt text-danger me-2"></i><strong>Location:</strong> ${cvData.city}</div>` : ''}
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <h6 class="fw-bold text-muted text-uppercase small mb-3">
                                        <i class="bi bi-lightning-fill me-1"></i>Skills Detected (${cvData.skills_count})
                                    </h6>
                                    <div class="d-flex flex-wrap gap-1">
                                        ${cvData.skills.map(s => `<span class="badge bg-primary bg-opacity-10 text-primary px-2 py-1">${s}</span>`).join('')}
                                        ${cvData.skills_count > 20 ? `<span class="badge bg-secondary bg-opacity-10 text-secondary px-2 py-1">+${cvData.skills_count - 20} more</span>` : ''}
                                    </div>
                                </div>
                            </div>

                            <!-- Full CV Text -->
                            <div>
                                <div class="d-flex justify-content-between align-items-center mb-2">
                                    <h6 class="fw-bold text-muted text-uppercase small mb-0">
                                        <i class="bi bi-body-text me-1"></i>Full Extracted Text
                                    </h6>
                                    <button class="btn btn-sm btn-outline-secondary" onclick="toggleCVText()">
                                        <i class="bi bi-chevron-down me-1" id="cvTextToggleIcon"></i><span id="cvTextToggleLabel">Show</span>
                                    </button>
                                </div>
                                <div id="cvFullTextBlock" style="display:none;">
                                    <pre class="p-3 bg-light rounded-3 border" style="white-space: pre-wrap; word-wrap: break-word; max-height: 500px; overflow-y: auto; font-size: 0.85rem; line-height: 1.6;">${escapeHtml(cvData.cv_text)}</pre>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>`;
        }

        // ── Job Matches Section ──
        if (Array.isArray(results) && results.length > 0) {
            html += `
                <div class="row g-4 justify-content-center">
                <div class="col-md-10">
                    <div class="d-flex justify-content-between align-items-center mb-4">
                        <h3 class="fw-bold mb-0">Top AI Recommendations</h3>
                        <button class="btn btn-outline-secondary btn-sm" onclick="window.location.href='/upload_page'">
                            <i class="bi bi-arrow-left me-2"></i>Upload New CV
                        </button>
                    </div>
            `;

            results.forEach((job, index) => {
                const components = job.components || {};
                const skillPct = Math.round((components.skill || 0) * 100);
                const textPct = Math.round((components.text || 0) * 100);
                const locPct = Math.round((components.location || 0) * 100);
                const expPct = Math.round((components.experience || 0) * 100);
                html += `
                    <div class="job-card d-flex align-items-center justify-content-between fade-in" style="animation-delay: ${index * 0.1}s">
                        <div class="d-flex align-items-center">
                            <div class="badge-score me-4 fs-5">${(job.score * 100).toFixed(0)}%</div>
                            <div>
                                <h5 class="fw-bold mb-1">${job.title}</h5>
                                <div class="text-secondary mb-1">
                                    <i class="bi bi-building me-2"></i>${job.company}
                                    <span class="mx-2">•</span>
                                    <i class="bi bi-geo-alt me-2"></i>${job.city}
                                </div>
                                <div class="small text-success">
                                    <i class="bi bi-graph-up-arrow me-1"></i>
                                    Skill ${skillPct}% • Text ${textPct}% • Location ${locPct}% • Exp ${expPct}%
                                </div>
                                <div class="d-flex flex-wrap gap-1 mt-2">
                                    <span class="badge bg-success bg-opacity-10 text-success border border-success border-opacity-25">
                                        ${job.matched_count || 0} matched skills
                                    </span>
                                    <span class="badge bg-warning bg-opacity-10 text-warning border border-warning border-opacity-25">
                                        ${job.missing_count || 0} gaps
                                    </span>
                                </div>
                            </div>
                        </div>
                        <div class="ms-3" style="min-width: 140px;">
                            <div class="d-flex flex-column gap-2">
                                <a href="/job-detail/${job.id}" class="btn btn-outline-primary btn-sm w-100">
                                    <i class="bi bi-info-circle me-1"></i>View Analysis
                                </a>
                                <button class="btn btn-light btn-sm w-100 track-btn" 
                                    data-id="${job.id}" 
                                    data-title="${escapeHtml(job.title)}" 
                                    data-company="${escapeHtml(job.company)}" 
                                    data-loc="${escapeHtml(job.city)}" 
                                    data-url="${job.url || ''}">
                                    <i class="bi bi-bookmark-plus me-1"></i>Track
                                </button>
                                <a href="${job.url}" target="_blank" class="btn btn-primary btn-sm w-100">
                                    <i class="bi bi-box-arrow-up-right me-1"></i>Apply
                                </a>
                            </div>
                        </div>
                    </div>
                `;
            });
            html += '</div></div>';
        } else{
            html += `
                <div class="row justify-content-center">
                    <div class="col-md-10">
                        <div class="alert alert-warning border-0 shadow-sm rounded-4 p-4 d-flex align-items-start gap-3">
                            <i class="bi bi-exclamation-triangle-fill fs-4"></i>
                            <div>
                                <div class="fw-bold mb-1">No job matches yet</div>
                                <div class="mb-3">
                                    You need to scan your CV first to see job recommendations.
                                </div>
                                <a href="/upload_page" class="btn btn-primary btn-sm rounded-pill px-3">
                                    <i class="bi bi-upload me-2"></i>Scan CV Now
                                </a>
                            </div>
                        </div>
                    </div>
                </div>  
            `;
        }


        container.innerHTML = html;

        // Also inject into search results just for demo
        loadDashboardMockData();

    } catch (error) {
        let msg = error.message;
        if (msg.includes('503')) msg = 'System is still initializing. Please wait and try again.';
        container.innerHTML = `<div class="alert alert-warning shadow-sm border-0 d-flex align-items-center gap-3">
            <i class="bi bi-exclamation-triangle-fill fs-4"></i>
            <div>
                <div class="fw-bold">Scan Incomplete</div>
                <div>${escapeHtml(msg)}</div>
            </div>
        </div>`;
    }
}

// Toggle full CV text visibility
function toggleCVText() {
    const block = document.getElementById('cvFullTextBlock');
    const icon = document.getElementById('cvTextToggleIcon');
    const label = document.getElementById('cvTextToggleLabel');
    if (!block) return;

    if (block.style.display === 'none') {
        block.style.display = 'block';
        icon.className = 'bi bi-chevron-up me-1';
        label.textContent = 'Hide';
    } else {
        block.style.display = 'none';
        icon.className = 'bi bi-chevron-down me-1';
        label.textContent = 'Show';
    }
}

// Escape HTML to prevent XSS in CV text display
function escapeHtml(text) {
    const str = String(text ?? '');
    return str
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function decodeHtmlEntities(text) {
    const textarea = document.createElement('textarea');
    textarea.innerHTML = text;
    return textarea.value;
}

async function loadJobDetail(index) {
    try {
        const response = await fetch(`/job/${index}`);
        const detail = await response.json();

        const modalBody = document.getElementById('jobModalBody');

        let html = `
            <div class="row mb-4">
                <div class="col-md-6">
                    <h5 class="mb-3">Overview</h5>
                    <p class="mb-1"><strong>Company:</strong> ${detail.company}</p>
                    <p class="mb-1"><strong>Location:</strong> ${detail.city}</p>
                    <p class="mb-1"><strong>Total Match:</strong> <span class="text-primary fw-bold">${(detail.score * 100).toFixed(1)}%</span></p>
                </div>
                <div class="col-md-6">
                    <h5 class="mb-3">Score Breakdown</h5>
                    <div class="progress mb-2" style="height: 10px;">
                        <div class="progress-bar bg-success" role="progressbar" style="width: ${(detail.components.skill * 100)}%"></div>
                    </div>
                    <small>Skill: ${(detail.components.skill * 100).toFixed(1)}%</small>
                </div>
            </div>

            <div class="mb-4">
                <h6 class="fw-bold mb-3 text-success">Matched Skills</h6>
                <div class="d-flex flex-wrap gap-2">
                    ${(detail.matched_skills || []).map(s =>
            `<span class="badge bg-success bg-opacity-10 text-success border border-success border-opacity-25 p-2">
                            ${s.skill} ${(s.user_prob * 100).toFixed(0)}%
                         </span>`
        ).join('') || '<span class="text-muted">No direct matches</span>'}
                </div>
            </div>
            
             <div>
                 <h6 class="fw-bold mb-3 text-danger">Missing / Required Skills</h6>
                 <div class="d-flex flex-wrap gap-2">
                    ${(detail.missing_skills || []).map(s =>
            `<span class="badge bg-danger bg-opacity-10 text-danger border border-danger border-opacity-25 p-2">
                            ${s.skill}
                         </span>`
        ).join('') || '<span class="text-muted">No missing skills detected!</span>'}
                </div>
            </div>
        `;

        if (modalBody) modalBody.innerHTML = html;
        const modal = new bootstrap.Modal(document.getElementById('jobModal'));
        modal.show();
    } catch (error) {
        showToast('Error', 'Failed to load details', 'danger');
    }
}

// Enhanced Skills Profile - Detailed Profile Page
async function loadEnhancedSkillsProfile() {
    const container = document.getElementById('skillsProfile');
    if (!container) return;

    try {
        // Fetch skills and CV data in parallel
        const [skillsResponse, cvResponse] = await Promise.all([
            fetch('/user-skills'),
            fetch('/api/cv-full')
        ]);

        const skills = await skillsResponse.json();
        const cvData = await cvResponse.json();

        // Handle empty state
        if (!cvData.active || !skills || skills.length === 0) {
            container.innerHTML = renderEmptyState();
            return;
        }

        // Normalize and sort skills
        const normalizedSkills = Array.isArray(skills) ? skills.map(skill => ({
            name: skill.name,
            is_core: Boolean(skill.is_core),
            probability: skill.probability || 0.5
        })) : [];

        // Separate skills
        const coreSkills = normalizedSkills.filter(s => s.is_core).sort((a, b) => b.probability - a.probability);
        const supportingSkills = normalizedSkills.filter(s => !s.is_core).sort((a, b) => b.probability - a.probability);
        
        // Calculate average confidence
        const avgConfidence = Math.round(
            (normalizedSkills.reduce((sum, s) => sum + s.probability, 0) / normalizedSkills.length) * 100
        );

        // Generate growth suggestions (top missing skills based on detected role)
        const growthSuggestions = generateGrowthSuggestions(normalizedSkills, cvData.role);

        // Build HTML
        const html = `
            <!-- Hero Section -->
            <div class="skills-hero">
                <div class="skills-hero-content">
                    <div class="d-flex justify-content-between align-items-start mb-2">
                        <div>
                            <h1 class="mb-2">${escapeHtml(cvData.role || 'Professional')}</h1>
                            <div class="d-flex gap-2 flex-wrap">
                                ${cvData.city ? `<span class="badge bg-white bg-opacity-75 text-dark"><i class="bi bi-geo-alt me-1"></i>${escapeHtml(cvData.city)}</span>` : ''}
                                ${cvData.email ? `<span class="badge bg-white bg-opacity-75 text-dark"><i class="bi bi-envelope me-1"></i>${escapeHtml(cvData.email)}</span>` : ''}
                            </div>
                        </div>
                        <small class="text-white-50">CV: ${escapeHtml(cvData.filename)}</small>
                    </div>

                    <!-- Profile Stats -->
                    <div class="profile-summary">
                        <div class="stat-card">
                            <span class="stat-number">${normalizedSkills.length}</span>
                            <span class="stat-label">Total Skills</span>
                        </div>
                        <div class="stat-card">
                            <span class="stat-number">${coreSkills.length}</span>
                            <span class="stat-label">Core Skills</span>
                        </div>
                        <div class="stat-card">
                            <span class="stat-number">${avgConfidence}%</span>
                            <span class="stat-label">Avg. Confidence</span>
                        </div>
                        <div class="stat-card">
                            <span class="stat-number">${supportingSkills.length}</span>
                            <span class="stat-label">Supporting</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- CTA Buttons -->
            <div class="skills-cta mb-4">
                <a href="/results-page" class="cta-button btn btn-primary">
                    <i class="bi bi-briefcase-fill"></i>View Matched Jobs
                </a>
                <a href="/interview-page" class="cta-button btn btn-success">
                    <i class="bi bi-chat-dots-fill"></i>Start Interview Practice
                </a>
                <a href="/upload_page" class="cta-button btn btn-info">
                    <i class="bi bi-upload"></i>Re-upload CV
                </a>
            </div>

            <!-- Core Skills Section -->
            <div class="skills-section">
                <h2 class="section-title">
                    <i class="bi bi-star-fill text-warning me-2"></i>Core Skills (${coreSkills.length})
                </h2>
                <div class="row g-3 mt-3">
                    ${coreSkills.length > 0 ? 
                        coreSkills.map(skill => renderSkillCard(skill, 'core')).join('') 
                        : '<p class="text-muted">No core skills detected.</p>'
                    }
                </div>
            </div>

            <!-- Supporting Skills Section -->
            <div class="skills-section">
                <h2 class="section-title">
                    <i class="bi bi-lightbulb text-info me-2"></i>Supporting Skills (${supportingSkills.length})
                </h2>
                <div class="row g-3 mt-3">
                    ${supportingSkills.length > 0 ? 
                        supportingSkills.map(skill => renderSkillCard(skill, 'supporting')).join('') 
                        : '<p class="text-muted">No supporting skills detected.</p>'
                    }
                </div>
            </div>

            <!-- Growth Suggestions Section -->
            <div class="skills-section">
                <h2 class="section-title">
                    <i class="bi bi-trending-up text-success me-2"></i>Growth Suggestions
                </h2>
                <div class="row g-3 mt-3">
                    ${growthSuggestions.length > 0 ? 
                        growthSuggestions.map((skill, idx) => `
                            <div class="col-lg-6">
                                <div class="skill-card">
                                    <div class="skill-info">
                                        <div class="skill-name">${escapeHtml(skill)}</div>
                                        <div class="text-muted small">Recommended for your role</div>
                                    </div>
                                    <span class="badge bg-success">Add</span>
                                </div>
                            </div>
                        `).join('')
                        : '<p class="text-muted">No growth suggestions at this time.</p>'
                    }
                </div>
            </div>
        `;

        container.innerHTML = html;

    } catch (error) {
        console.error('Error loading skills profile:', error);
        container.innerHTML = `
            <div class="alert alert-danger border-0 rounded-3">
                <i class="bi bi-exclamation-triangle me-2"></i>Failed to load skills profile. Please try again.
            </div>
        `;
    }
}

function renderSkillCard(skill, type) {
    const percentage = Math.round(skill.probability * 100);
    const badgeClass = type === 'core' ? 'badge-core' : 'badge-supporting';
    const badgeText = type === 'core' ? 'CORE' : 'SUPPORTING';
    const barColor = type === 'core' ? 'success' : 'info';

    return `
        <div class="col-lg-6 col-xl-4">
            <div class="skill-card">
                <div class="skill-info">
                    <div class="skill-name">${escapeHtml(skill.name)}</div>
                    <span class="skill-badge ${badgeClass}">${badgeText}</span>
                    <div class="progress-container">
                        <div class="progress">
                            <div class="progress-bar bg-${barColor}" style="width: ${percentage}%"></div>
                        </div>
                    </div>
                </div>
                <div class="skill-confidence">${percentage}%</div>
            </div>
        </div>
    `;
}

function renderEmptyState() {
    return `
        <div class="empty-state">
            <div class="empty-state-icon">
                <i class="bi bi-file-earmark-pdf"></i>
            </div>
            <h2 class="empty-state-title">No Skills Profile Yet</h2>
            <p class="empty-state-text">Upload your CV to extract and analyze your professional skills profile.</p>
            <a href="/upload_page" class="btn btn-primary btn-lg">
                <i class="bi bi-upload me-2"></i>Upload Your CV
            </a>
        </div>
    `;
}

function generateGrowthSuggestions(currentSkills, role) {
    const currentSkillNames = new Set(currentSkills.map(s => s.name.toLowerCase()));
    
    let suggestedSkills = [];
    
    // Normalize role to lowercase for comparison
    const normalizedRole = (role || '').toLowerCase();
    
    // Role-based skill suggestions
    if (normalizedRole.includes('sales') || normalizedRole.includes('bán hàng') || normalizedRole.includes('business development')) {
        // Sales/Business Development skills
        suggestedSkills = [
            'CRM', 'Lead Generation', 'Negotiation', 'Customer Relationship Management',
            'Sales Forecasting', 'Communication', 'Market Research', 'Excel', 'Presentation Skills',
            'Pipeline Management', 'Client Management', 'Strategic Planning'
        ];
    } else if (normalizedRole.includes('account') || normalizedRole.includes('finance') || normalizedRole.includes('tài chính') || normalizedRole.includes('kế toán')) {
        // Accounting/Finance skills
        suggestedSkills = [
            'Excel', 'Financial Reporting', 'Taxes', 'Accounting Software', 'Budgeting',
            'Data Entry', 'Compliance', 'GAAP', 'Audit', 'Cost Analysis',
            'Reconciliation', 'P&L Statement', 'Financial Analysis'
        ];
    } else if (normalizedRole.includes('developer') || normalizedRole.includes('engineer') || normalizedRole.includes('programmer') || 
               normalizedRole.includes('devops') || normalizedRole.includes('architect') || normalizedRole.includes('cntt') || 
               normalizedRole.includes('it ')) {
        // IT/Developer skills
        suggestedSkills = [
            'Cloud Computing', 'Docker', 'Kubernetes', 'CI/CD', 'API Development',
            'Microservices', 'System Design', 'Machine Learning', 'DevOps', 'AWS',
            'Azure', 'GCP', 'GraphQL', 'Data Security', 'Testing Automation'
        ];
    } else if (normalizedRole.includes('marketing') || normalizedRole.includes('market') || normalizedRole.includes('thị trường')) {
        // Marketing skills
        suggestedSkills = [
            'Digital Marketing', 'SEO', 'Content Marketing', 'Social Media Marketing',
            'Email Marketing', 'Analytics', 'Google Analytics', 'A/B Testing',
            'Brand Strategy', 'Market Research', 'Campaign Management', 'Communication'
        ];
    } else if (normalizedRole.includes('hr') || normalizedRole.includes('human resources') || normalizedRole.includes('nhân sự')) {
        // HR skills
        suggestedSkills = [
            'Recruitment', 'Employee Relations', 'Performance Management', 'Payroll',
            'Training & Development', 'HRIS', 'Labor Laws', 'Communication',
            'Conflict Resolution', 'Onboarding', 'Excel', 'Data Management'
        ];
    } else if (normalizedRole.includes('manager') || normalizedRole.includes('lead') || normalizedRole.includes('director') || normalizedRole.includes('quản lý')) {
        // Management skills
        suggestedSkills = [
            'Project Management', 'Team Leadership', 'Strategic Planning', 'Decision Making',
            'Communication', 'Mentoring', 'Budget Management', 'Risk Management',
            'Agile Methodology', 'Performance Metrics', 'Stakeholder Management', 'Excel'
        ];
    } else {
        // Default/General professional skills
        suggestedSkills = [
            'Communication', 'Problem Solving', 'Project Management', 'Excel',
            'Time Management', 'Leadership', 'Teamwork', 'Strategic Thinking',
            'Data Analysis', 'Presentation Skills', 'Critical Thinking', 'Adaptability'
        ];
    }
    
    // Filter out skills already in the current skill set
    const suggestions = suggestedSkills.filter(skill => !currentSkillNames.has(skill.toLowerCase()));
    
    return suggestions.slice(0, 6); // Return top 6 suggestions
}

async function loadSkills() {
    const container = document.getElementById('skillsList');
    if (!container) return;

    container.innerHTML = '<div class="text-center py-5"><div class="spinner-border text-primary"></div></div>';

    try {
        const response = await fetch('/user-skills');
        const skills = await response.json();
        const normalizedSkills = Array.isArray(skills) ? skills.map(skill => ({
            name: skill.name,
            is_core: Boolean(skill.is_core),
            tag: skill.tag || ''
        })) : [];

        if (!skills || skills.length === 0) {
            container.innerHTML = `
                <div class="alert alert-warning border-0 shadow-sm rounded-4 d-flex align-items-start gap-3">
                    <i class="bi bi-info-circle-fill fs-4"></i>
                    <div>
                        <div class="fw-bold mb-1">No skills detected yet</div>
                        <div class="mb-2">Upload and scan your CV to extract your skill profile.</div>
                        <a href="/upload_page" class="btn btn-primary btn-sm rounded-pill px-3">
                            <i class="bi bi-upload me-1"></i>Scan CV
                        </a>
                    </div>
                </div>
            `;
            return;
        }

        const colors = ['primary', 'success', 'info', 'warning', 'danger'];
        let html = `
            <div class="d-flex justify-content-between align-items-center mb-4">
                <h3 class="fw-bold mb-0">Extracted Skill Profile <span class="badge bg-primary rounded-pill ms-2">${skills.length}</span></h3>
                <a href="/upload_page" class="btn btn-outline-secondary btn-sm">
                    <i class="bi bi-arrow-left me-2"></i>New CV
                </a>
            </div>
            <div class="row g-3">
        `;
        skills.forEach(skill => {
            const className = skill.is_core ? 'badge bg-primary' : 'badge bg-secondary';
            html += `<span class="${className} p-2">${skill.name}</span>`;
        });

        html += '</div>';
        container.innerHTML = html;

    } catch (error) {
        container.innerHTML = `
            <div class="alert alert-danger border-0 rounded-4">
                <i class="bi bi-exclamation-triangle me-2"></i>Failed to load skills. Please try again.
            </div>
        `;
        console.error(error);
    }
}

async function loadStatistics() {
    const container = document.getElementById('statisticsDiv');
    if (!container) return;

    container.innerHTML = '<div class="text-center py-5"><div class="spinner-border text-primary"></div></div>';

    try {
        const response = await fetch('/statistics');
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.error || 'Failed to load statistics');
        }
        const stats = await response.json();
        container.innerHTML = `
            <div class="d-flex justify-content-between align-items-center mb-4">
                <h3 class="fw-bold mb-0">Database Statistics</h3>
                <a href="/upload_page" class="btn btn-outline-secondary btn-sm">
                    <i class="bi bi-arrow-left me-2"></i>New CV
                </a>
            </div>
            <div class="row g-4">
                <div class="col-md-3 col-6">
                    <div class="card p-3 text-center border-0 shadow-sm rounded-4">
                        <div class="display-6 fw-bold text-primary">${stats.total_jobs}</div>
                        <div class="small text-muted mt-1">Total Jobs</div>
                    </div>
                </div>
                <div class="col-md-3 col-6">
                    <div class="card p-3 text-center border-0 shadow-sm rounded-4">
                        <div class="display-6 fw-bold text-success">${stats.user_skills}</div>
                        <div class="small text-muted mt-1">Your Skills</div>
                    </div>
                </div>
                <div class="col-md-3 col-6">
                    <div class="card p-3 text-center border-0 shadow-sm rounded-4">
                        <div class="display-6 fw-bold text-warning">${stats.avg_job_skills}</div>
                        <div class="small text-muted mt-1">Avg Skills/Job</div>
                    </div>
                </div>
                <div class="col-md-3 col-6">
                    <div class="card p-3 text-center border-0 shadow-sm rounded-4">
                        <div class="display-6 fw-bold text-info">${stats.median_job_skills}</div>
                        <div class="small text-muted mt-1">Median Skills/Job</div>
                    </div>
                </div>
            </div>
        `;
    } catch (e) {
        if (!container) return;
        container.innerHTML = `
            <div class="alert alert-warning border-0 shadow-sm rounded-4 d-flex align-items-start gap-3">
                <i class="bi bi-info-circle-fill fs-4"></i>
                <div>
                    <div class="fw-bold mb-1">Scan your CV first</div>
                    <div class="mb-2">${e.message || 'Upload and scan your CV to see personalized statistics.'}</div>
                    <a href="/upload_page" class="btn btn-primary btn-sm rounded-pill px-3">
                        <i class="bi bi-upload me-1"></i>Scan CV
                    </a>
                </div>
            </div>
        `;
    }
}

function showToast(title, message, type = 'primary') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 end-0 m-3 shadow-lg`;
    alertDiv.style.zIndex = '9999';

    const strong = document.createElement('strong');
    strong.textContent = title;
    alertDiv.appendChild(strong);
    alertDiv.appendChild(document.createTextNode(` ${message}`));

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'btn-close';
    closeBtn.setAttribute('data-bs-dismiss', 'alert');
    alertDiv.appendChild(closeBtn);

    document.body.appendChild(alertDiv);

    setTimeout(() => {
        alertDiv.remove();
    }, 4000);
}


/* --- Mock Interview Interaction --- */
let interviewState = {
    active: false,
    history: [],
    questionCount: 0,
    detectedSkills: new Set(),
    sessionId: null,
    canPersist: false
};

const INTERVIEW_LOCAL_SESSION_KEY = 'jobmatch_interview_session';
localStorage.removeItem(INTERVIEW_LOCAL_SESSION_KEY);

function attachAnalysisToLatestUserTurn(analysis) {
    if (!analysis) return;
    for (let i = interviewState.history.length - 1; i >= 0; i--) {
        const turn = interviewState.history[i];
        if (turn && turn.role === 'user') {
            turn.analysis = analysis;
            return;
        }
    }
}

function normalizeInterviewHistory(history = []) {
    return history.map(turn => {
        if (!turn || typeof turn !== 'object') return turn;
        const normalized = { ...turn };
        if (normalized.role === 'user' && !Object.prototype.hasOwnProperty.call(normalized, 'analysis')) {
            normalized.analysis = null;
        }
        return normalized;
    });
}

function getInterviewSessionTitle() {
    const role = document.getElementById('interview-role-display')?.textContent?.trim();
    if (role && role !== 'Analyze CV first') return `Mock Interview - ${role}`;
    return 'Mock Interview';
}

async function saveInterviewSession() {
    if (!interviewState.canPersist || !interviewState.history.length) return;
    const payload = {
        id: interviewState.sessionId,
        title: getInterviewSessionTitle(),
        history: normalizeInterviewHistory(interviewState.history),
        question_count: interviewState.questionCount,
        detected_skills: Array.from(interviewState.detectedSkills)
    };
    try {
        const response = await fetch('/interview/session', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (response.status === 401) {
            interviewState.canPersist = false;
            return;
        }
        const data = await response.json();
        if (data.id) interviewState.sessionId = data.id;
        loadInterviewSessionList();
    } catch (err) {
        console.warn('Failed to save interview session', err);
    }
}

function renderInterviewEmptyState() {
    const messagesDiv = document.getElementById('chat-messages');
    if (!messagesDiv) return;
    messagesDiv.innerHTML = `
        <div class="text-center text-muted my-5">
            <div class="mb-3">
                <i class="bi bi-chat-quote display-4 text-primary opacity-50"></i>
            </div>
            <h5>Ready for your mock interview?</h5>
            <p>The AI will ask you questions based on your CV and the target job description.</p>
            <button class="btn btn-primary px-4 py-2 mt-2 shine-effect" onclick="startInterview();">
                <i class="bi bi-play-circle me-2"></i>Start Interview
            </button>
        </div>
    `;
}

function resetInterviewState({ keepControls = false } = {}) {
    interviewState.active = false;
    interviewState.history = [];
    interviewState.questionCount = 0;
    interviewState.detectedSkills = new Set();
    interviewState.sessionId = null;
    updateQuestionCounter(0);
    const liveSkillsCard = document.getElementById('live-skills-card');
    const liveSkillsContainer = document.getElementById('live-skills-container');
    if (liveSkillsCard) liveSkillsCard.style.display = 'none';
    if (liveSkillsContainer) liveSkillsContainer.innerHTML = '';
    toggleChatControls(keepControls);
}

function renderInterviewHistory(history = []) {
    const messagesDiv = document.getElementById('chat-messages');
    if (!messagesDiv) return;
    messagesDiv.innerHTML = '';
    history.forEach(turn => {
        if (turn && turn.role && turn.content) addChatMessage(turn.role, turn.content);
    });
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function restoreInterviewSessionPayload(payload) {
    if (!payload || !Array.isArray(payload.history) || payload.history.length === 0) return;
    interviewState.sessionId = payload.id || null;
    interviewState.history = payload.history;
    interviewState.questionCount = payload.question_count || payload.questionCount || 0;
    interviewState.detectedSkills = new Set(payload.detected_skills || payload.detectedSkills || []);
    interviewState.active = false;
    renderInterviewHistory(interviewState.history);
    updateQuestionCounter(interviewState.questionCount);
    updateLiveSkillsUI();
    toggleChatControls(true);
    interviewState.active = true;
}

async function loadLatestInterviewSession() {
    const messagesDiv = document.getElementById('chat-messages');
    if (!messagesDiv) return;
    localStorage.removeItem(INTERVIEW_LOCAL_SESSION_KEY);
    try {
        const response = await fetch('/interview/session/latest');
        const data = await response.json();
        interviewState.canPersist = !data.requires_login;
        if (data.requires_login) {
            resetInterviewState();
            renderInterviewEmptyState();
            return;
        }
        if (data.session) {
            restoreInterviewSessionPayload(data.session);
            return;
        }
    } catch (err) {
        console.warn('Failed to load latest interview session', err);
    }
}

async function loadInterviewSessionList() {
    const list = document.getElementById('interview-session-list');
    if (!list) return;
    try {
        const response = await fetch('/interview/sessions');
        const data = await response.json();
        interviewState.canPersist = !data.requires_login;
        if (data.requires_login) {
            list.innerHTML = '<small class="text-muted">Đăng nhập để lưu và xem lại lịch sử chat.</small>';
            return;
        }
        const sessions = data.sessions || [];
        if (!sessions.length) {
            list.innerHTML = '<small class="text-muted">No saved session yet.</small>';
            return;
        }
        list.innerHTML = '';
        sessions.forEach(item => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'interview-session-item';
            btn.innerHTML = `<span class="d-block fw-bold text-truncate">${escapeHtml(item.title || 'Mock Interview')}</span><span class="text-muted">${item.question_count || 0} questions - ${escapeHtml(item.updated_at || '')}</span>`;
            btn.addEventListener('click', () => loadInterviewSessionById(item.id));
            list.appendChild(btn);
        });
    } catch (err) {
        list.innerHTML = '<small class="text-muted">No saved session yet.</small>';
    }
}

async function loadInterviewSessionById(id) {
    try {
        const response = await fetch(`/interview/session/${id}`);
        const data = await response.json();
        if (data.session) restoreInterviewSessionPayload(data.session);
    } catch (err) {
        showToast('Error', 'Failed to load interview session.', 'danger');
    }
}

function newInterviewChat() {
    resetInterviewState();
    renderInterviewEmptyState();
    showToast('Đoạn chat mới', interviewState.canPersist ? 'Bạn có thể bắt đầu phiên phỏng vấn mới.' : 'Phiên này chỉ lưu tạm vì bạn chưa đăng nhập.', 'info');
}

async function clearInterviewHistory() {
    const ok = confirm('Xóa toàn bộ lịch sử chat Mock Interview của tài khoản hiện tại?');
    if (!ok) return;
    resetInterviewState();
    renderInterviewEmptyState();
    localStorage.removeItem(INTERVIEW_LOCAL_SESSION_KEY);
    if (!interviewState.canPersist) {
        const list = document.getElementById('interview-session-list');
        if (list) list.innerHTML = '<small class="text-muted">Đăng nhập để lưu và xem lại lịch sử chat.</small>';
        showToast('Đã xóa', 'Lịch sử chat tạm trên trình duyệt đã được xóa.', 'success');
        return;
    }
    try {
        const response = await fetch('/interview/sessions', { method: 'DELETE' });
        const data = await response.json();
        await loadInterviewSessionList();
        showToast('Đã xóa lịch sử', `Đã xóa ${data.deleted || 0} phiên chat.`, 'success');
    } catch (err) {
        showToast('Error', 'Failed to delete interview history.', 'danger');
    }
}

async function startInterview() {
    // 1. Fetch user profile for context
    try {
        const response = await fetch('/api/user-profile');
        const profile = await response.json();

        if (profile.active) {
            document.getElementById('interview-role-display').textContent = profile.role;
            const statusBadge = document.getElementById('interview-status-badge');
            const statusLink = document.getElementById('interview-status-link');

            if (statusBadge) statusBadge.classList.remove('d-none');
            if (statusLink) statusLink.classList.add('d-none');

            // Update Job Fit Stats
            const jobFitBox = document.getElementById('job-fit-stats');
            if (jobFitBox) {
                jobFitBox.style.display = 'block';
                document.getElementById('target-job-name').textContent = profile.target_job;
                document.getElementById('target-match-score').textContent = profile.match_score + '%';
                document.getElementById('target-match-progress').style.width = profile.match_score + '%';
            }
        } else {
            showToast('Warning', 'Please upload a CV first for a better interview experience.', 'warning');
        }
    } catch (e) {
        console.error("Failed to fetch profile", e);
    }

    const messagesDiv = document.getElementById('chat-messages');
    messagesDiv.innerHTML = ''; // Clear start prompt

    interviewState.active = true;
    interviewState.history = [];
    interviewState.questionCount = 0;
    interviewState.sessionId = null;
    interviewState.detectedSkills = new Set();
    toggleChatControls(true);
    updateQuestionCounter(0);

    // Initial Greeting from Backend
    const typingId = showTypingIndicator();
    try {
        const response = await fetch('/interview/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: 'init_interview', history: [] })
        });
        const data = await response.json();
        removeTypingIndicator(typingId);
        if (data.reply) {
            addChatMessage('ai', data.reply);
            interviewState.history.push({ role: 'ai', content: data.reply });
            saveInterviewSession();
        }
    } catch (e) {
        removeTypingIndicator(typingId);
        const fallback = "Hello! Let's start the interview. Can you introduce yourself?";
        addChatMessage('ai', fallback);
        interviewState.history.push({ role: 'ai', content: fallback });
        saveInterviewSession();
    }
}

async function startInterviewWithTopic(topicKey, topicPrompt) {
    // Start the interview first (get greeting)
    await startInterview();
    // Then auto-send the topic as the user's first message
    if (interviewState.active && topicPrompt) {
        // Small delay so the greeting appears first
        setTimeout(async () => {
            addChatMessage('user', topicPrompt);
            interviewState.history.push({ role: 'user', content: topicPrompt });

            const typingId = showTypingIndicator();
            try {
                const response = await fetch('/interview/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        message: topicPrompt,
                        history: normalizeInterviewHistory(interviewState.history),
                        topic_start: topicKey
                    })
                });
                const data = await response.json();
                removeTypingIndicator(typingId);
                if (data.reply) {
                    attachAnalysisToLatestUserTurn(data.analysis);
                    addChatMessage('ai', data.reply);
                    interviewState.history.push({ role: 'ai', content: data.reply });
                    interviewState.questionCount++;
                    updateQuestionCounter(interviewState.questionCount);
                    saveInterviewSession();
                }
            } catch (e) {
                removeTypingIndicator(typingId);
                addChatMessage('ai', "Let's explore that topic. Tell me more about your experience.");
            }
        }, 800);
    }
}

function toggleChatControls(active) {
    const input = document.getElementById('chat-input');
    const btn = document.getElementById('chat-send-btn');
    if (input) { input.disabled = !active; if (active) input.focus(); }
    if (btn) btn.disabled = !active;
}

function updateQuestionCounter(count) {
    const el = document.getElementById('interview-question-count');
    if (el) el.textContent = count;
}

async function handleChatSubmit(e) {
    e.preventDefault();
    const input = document.getElementById('chat-input');
    const message = input.value.trim();

    if (!message || !interviewState.active) return;

    // 1. Add User Message to DOM and history
    addChatMessage('user', message);
    interviewState.history.push({ role: 'user', content: message });
    saveInterviewSession();
    input.value = '';
    interviewState.questionCount++;
    updateQuestionCounter(interviewState.questionCount);

    // 2. Show Typing Indicator
    const typingId = showTypingIndicator();

    // 3. Call backend with updated history
    try {
        const response = await fetch('/interview/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message, history: normalizeInterviewHistory(interviewState.history) })
        });

        const data = await response.json();
        removeTypingIndicator(typingId);

        if (data.reply) {
            attachAnalysisToLatestUserTurn(data.analysis);
            addChatMessage('ai', data.reply);
            interviewState.history.push({ role: 'ai', content: data.reply });
            
            // Update Live Skills in UI
            if (data.analysis && data.analysis.mentioned_skills) {
                data.analysis.mentioned_skills.forEach(s => interviewState.detectedSkills.add(s));
                updateLiveSkillsUI();
            }

            // If backend says response was too shallow, undo the question counter increment
            if (data.shallow) {
                interviewState.questionCount = Math.max(0, interviewState.questionCount - 1);
                updateQuestionCounter(interviewState.questionCount);
            }
            saveInterviewSession();
        } else {
            const fallback = "I'm having trouble connecting. Let's try another question.";
            addChatMessage('ai', fallback);
            interviewState.history.push({ role: 'ai', content: fallback });
            saveInterviewSession();
        }

    } catch (err) {
        removeTypingIndicator(typingId);
        const errMsg = "Error connecting to AI service. Please try again.";
        addChatMessage('ai', errMsg);
        interviewState.history.push({ role: 'ai', content: errMsg });
        saveInterviewSession();
    }
}

function formatInterviewText(text) {
    const escaped = escapeHtml(text);
    return escaped
        .replace(/\[\*\*(.*?)\*\*\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer"><strong>$1</strong></a>')
        .replace(/\[(.*?)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
}

function appendFormattedInterviewText(container, text) {
    const formatted = formatInterviewText(text);
    const parts = formatted.split(/(<a .*?<\/a>|<strong>.*?<\/strong>)/g);

    parts.forEach(part => {
        if (!part) return;
        const linkMatch = part.match(/^<a href="(https?:\/\/[^"]+)" target="_blank" rel="noopener noreferrer">(.*?)<\/a>$/);
        const boldMatch = part.match(/^<strong>(.*?)<\/strong>$/);
        if (linkMatch) {
            const a = document.createElement('a');
            a.href = decodeHtmlEntities(linkMatch[1]);
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
            const innerBold = linkMatch[2].match(/^<strong>(.*?)<\/strong>$/);
            if (innerBold) {
                const strong = document.createElement('strong');
                strong.textContent = decodeHtmlEntities(innerBold[1]);
                a.appendChild(strong);
            } else {
                a.textContent = decodeHtmlEntities(linkMatch[2]);
            }
            container.appendChild(a);
        } else if (boldMatch) {
            const strong = document.createElement('strong');
            strong.textContent = decodeHtmlEntities(boldMatch[1]);
            container.appendChild(strong);
        } else {
            container.appendChild(document.createTextNode(decodeHtmlEntities(part)));
        }
    });
}

function addChatMessage(role, text) {
    const messagesDiv = document.getElementById('chat-messages');
    const bubble = document.createElement('div');
    const textNode = document.createElement('span');
    const metaNode = document.createElement('span');
    const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    bubble.className = `chat-bubble ${role} d-flex flex-column`;
    appendFormattedInterviewText(textNode, text);
    metaNode.className = 'meta';
    metaNode.textContent = timestamp;
    bubble.appendChild(textNode);
    bubble.appendChild(metaNode);

    messagesDiv.appendChild(bubble);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    // Note: history tracking is handled explicitly by each caller
}

function showTypingIndicator() {
    const messagesDiv = document.getElementById('chat-messages');
    const id = 'typing-' + Date.now();
    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble ai';
    bubble.id = id;
    bubble.innerHTML = '<div class="bg-dot-pulse p-2 mx-3"></div>';
    messagesDiv.appendChild(bubble);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    return id;
}

function removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

async function endInterview() {
    if (!interviewState.active) return;

    if (!confirm("Are you sure you want to end the interview session?")) return;

    interviewState.active = false;
    toggleChatControls(false);

    // Fetch summary from backend
    try {
        const response = await fetch('/interview/summary', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ history: normalizeInterviewHistory(interviewState.history) })
        });
        const summary = await response.json();

        // 1. Fill Overall Score
        const overallEl = document.getElementById('summary-overall-score');
        if (overallEl) {
            animateValue(overallEl, 0, summary.scores.overall, 1500);
        }

        // 2. Fill Level and Feedback
        document.getElementById('summary-level').textContent = summary.assessment;
        document.getElementById('summary-feedback').textContent = summary.feedback;
        document.getElementById('summary-topics-count').textContent = summary.questions_answered;

        // 3. Render Strengths (Skills)
        const skillsContainer = document.getElementById('summary-skills');
        if (skillsContainer) {
            skillsContainer.innerHTML = '';
            (summary.detected_skills || []).forEach(s => {
                const badge = document.createElement('span');
                badge.className = 'badge bg-primary bg-opacity-10 text-primary px-3 py-2 border border-primary border-opacity-25';
                badge.textContent = s;
                skillsContainer.appendChild(badge);
            });
        }

        // 4. Render Dimension Bars
        const barsContainer = document.getElementById('summary-scores-bars');
        if (barsContainer) {
            const scores = summary.scores;
            barsContainer.innerHTML = `
                <div class="mb-3">
                    <div class="d-flex justify-content-between small mb-1">
                        <span>Technical Fit</span>
                        <span class="fw-bold">${scores.technical}%</span>
                    </div>
                    <div class="progress" style="height: 6px;">
                        <div class="progress-bar bg-primary" style="width: ${scores.technical}%"></div>
                    </div>
                </div>
                <div class="mb-3">
                    <div class="d-flex justify-content-between small mb-1">
                        <span>Communication</span>
                        <span class="fw-bold">${scores.communication}%</span>
                    </div>
                    <div class="progress" style="height: 6px;">
                        <div class="progress-bar bg-info" style="width: ${scores.communication}%"></div>
                    </div>
                </div>
                <div class="mb-0">
                    <div class="d-flex justify-content-between small mb-1">
                        <span>STAR Structure</span>
                        <span class="fw-bold">${scores.structure}%</span>
                    </div>
                    <div class="progress" style="height: 6px;">
                        <div class="progress-bar bg-success" style="width: ${scores.structure}%"></div>
                    </div>
                </div>
            `;
        }

        // 5. Show Modal
        const modal = new bootstrap.Modal(document.getElementById('interviewSummaryModal'));
        modal.show();
        saveInterviewSession();

    } catch (err) {
        console.error("Summary error:", err);
        showToast('Error', 'Failed to generate interview assessment.', 'danger');
    }
}

function updateLiveSkillsUI() {
    const container = document.getElementById('live-skills-container');
    const card = document.getElementById('live-skills-card');
    if (!container || interviewState.detectedSkills.size === 0) return;
    
    card.style.display = 'block';
    container.innerHTML = '';
    Array.from(interviewState.detectedSkills).forEach(skill => {
        const badge = document.createElement('span');
        badge.className = 'badge bg-success bg-opacity-10 text-success border border-success border-opacity-25 animate__animated animate__bounceIn';
        badge.style.fontSize = '0.7rem';
        badge.textContent = skill;
        container.appendChild(badge);
    });
}


function downloadTranscript() {
    if (interviewState.history.length === 0) {
        alert("No transcript available yet.");
        return;
    }

    const text = interviewState.history.map(m => `${m.role.toUpperCase()}: ${m.content}`).join('\n\n');
    const blob = new Blob([text], { type: 'text/plain' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'Interview_Transcript.txt';
    a.click();
}

/* --- Salary Prediction Logic (Real API) --- */
async function handleSalaryPredict(e) {
    e.preventDefault();

    const roleInput = document.getElementById('salary-role');
    const expInput = document.getElementById('salary-exp');
    const locInput = document.getElementById('salary-loc');
    const btn = e.target.querySelector('button[type="submit"]');

    const role = roleInput.value;
    const exp = expInput.value;
    const location = locInput ? locInput.value : '';

    // Collect checked skills
    const skills = [];
    ['sk1', 'sk2', 'sk3', 'sk4'].forEach(id => {
        const cb = document.getElementById(id);
        if (cb && cb.checked) {
            skills.push(cb.nextElementSibling.textContent);
        }
    });

    // UI Loading State
    const originalBtnText = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Calculating...';
    btn.disabled = true;

    try {
        const response = await fetch('/api/salary-estimate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ role, exp, location, skills })
        });

        const data = await response.json();

        // Update UI
        const placeholder = document.getElementById('salary-placeholder');
        const resultSection = document.getElementById('salary-result');

        if (placeholder && resultSection) {
            placeholder.classList.add('d-none');
            resultSection.classList.remove('d-none');

            // Animate numbers
            if (data.min && data.max) {
                animateValue(document.getElementById('salary-min'), 0, data.min, 1000);
                animateValue(document.getElementById('salary-max'), 0, data.max, 1000);
            }
        }

    } catch (error) {
        showToast('Error', 'Failed to fetch salary estimate', 'danger');
        console.error(error);
    } finally {
        btn.innerHTML = originalBtnText;
        btn.disabled = false;
    }
}

function animateValue(obj, start, end, duration) {
    if (!obj) return;
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        obj.innerHTML = Math.floor(progress * (end - start) + start).toLocaleString();
        if (progress < 1) {
            window.requestAnimationFrame(step);
        }
    };
    window.requestAnimationFrame(step);
}

async function autoFillSalaryFromCV() {
    try {
        const response = await fetch('/api/user-profile');
        const profile = await response.json();

        if (profile.active) {
            // Role matching (simple select value match)
            const roleSelect = document.getElementById('salary-role');
            if (roleSelect) {
                // Try to find matching option, else add it
                let found = false;
                for (let i = 0; i < roleSelect.options.length; i++) {
                    if (roleSelect.options[i].text.toLowerCase().includes(profile.role.toLowerCase())) {
                        roleSelect.selectedIndex = i;
                        found = true;
                        break;
                    }
                }
                if (!found) {
                    const opt = document.createElement('option');
                    opt.text = profile.role;
                    roleSelect.add(opt);
                    roleSelect.selectedIndex = roleSelect.options.length - 1;
                }
            }

            // Location
            const locSelect = document.getElementById('salary-loc');
            if (locSelect && profile.city) {
                for (let i = 0; i < locSelect.options.length; i++) {
                    if (locSelect.options[i].text.toLowerCase().includes(profile.city.toLowerCase())) {
                        locSelect.selectedIndex = i;
                        break;
                    }
                }
            }

            // Experience (Mocking some default since we don't have exact year extraction in state yet, but let's assume 3 for now if detected role)
            document.getElementById('salary-exp').value = 3;
            document.getElementById('exp-val').textContent = '3 years';

            showToast('Auto-filled', 'Data imported from your CV analysis.', 'success');
        } else {
            showToast('Warning', 'Analyze your CV first to use auto-fill.', 'warning');
        }
    } catch (e) {
        showToast('Error', 'Could not fetch profile data.', 'danger');
    }
}

let currentSearchOffset = 0;
const SEARCH_LIMIT = 20;
let currentSortOrder = 'newest';  // Track current sort order

// Function to change sort order and refresh search
function changeSortOrder(sortValue, displayText, element) {
    currentSortOrder = sortValue;

    // Update button text
    const btn = document.getElementById('sort-dropdown-btn');
    if (btn) btn.textContent = `Sort by: ${displayText}`;

    // Update active state in dropdown
    document.querySelectorAll('.dropdown-item[data-sort]').forEach(item => {
        item.classList.remove('active');
    });
    if (element) element.classList.add('active');

    // Trigger new search
    handleJobSearch();
}

async function handleJobSearch() {
    currentSearchOffset = 0; // Reset offset on new search
    const queryInput = document.getElementById('job-search-input');
    const locationSelect = document.getElementById('search-city-filter');
    const resultsDiv = document.getElementById('searchResults');
    const countSpan = document.getElementById('search-results-count');
    const loadMoreBtn = document.getElementById('btn-load-more');

    if (!resultsDiv || !queryInput) return;

    const query = queryInput.value;
    const location = locationSelect ? locationSelect.value : 'All Locations';

    // Collect Experience Filters
    const expArr = [];
    if (document.getElementById('exp-intern')?.checked) expArr.push('intern');
    if (document.getElementById('exp-junior')?.checked) expArr.push('junior');
    if (document.getElementById('exp-senior')?.checked) expArr.push('senior');
    if (document.getElementById('exp-lead')?.checked) expArr.push('lead');
    const expParam = expArr.join(',');

    // Collect Job Type Filters
    const typeArr = [];
    if (document.getElementById('type-full')?.checked) typeArr.push('full');
    if (document.getElementById('type-part')?.checked) typeArr.push('part');
    if (document.getElementById('type-remote')?.checked) typeArr.push('remote');
    if (document.getElementById('type-contract')?.checked) typeArr.push('contract');
    const typeParam = typeArr.join(',');

    // Collect Salary Filter
    const salaryRange = document.getElementById('search-salary-range');
    const minSalary = salaryRange ? salaryRange.value : 0;

    resultsDiv.innerHTML = '<div class="col-12 text-center py-5"><div class="spinner-border text-primary"></div><p class="mt-2 text-muted">Searching the database...</p></div>';

    try {
        const url = `/api/search?q=${encodeURIComponent(query)}&location=${encodeURIComponent(location)}&offset=0&limit=${SEARCH_LIMIT}&exp=${expParam}&type=${typeParam}&min_salary=${minSalary}&sort=${currentSortOrder}`;
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error(`Server responded with ${response.status}`);
        }
        
        const data = await response.json();

        if (data.initializing) {
            resultsDiv.innerHTML = '<div class="col-12 text-center py-5 text-info"><div class="spinner-border spinner-border-sm me-2"></div><p class="mt-2">Search service is still initializing. Please wait...</p></div>';
            setTimeout(handleJobSearch, 3000);
            return;
        }

        if (countSpan) countSpan.textContent = `(${data.total} results)`;
        resultsDiv.innerHTML = '';

        if (data.jobs.length === 0) {
            resultsDiv.innerHTML = '<div class="col-12 text-center py-5 text-muted"><i class="bi bi-search fs-1 opacity-25"></i><p class="mt-2">No jobs found matching your criteria.</p></div>';
            if (loadMoreBtn) loadMoreBtn.parentElement.classList.add('d-none');
            return;
        }

        renderJobsBatch(data.jobs);

        // Toggle Load More button
        if (loadMoreBtn) {
            if (data.has_more) {
                loadMoreBtn.parentElement.classList.remove('d-none');
            } else {
                loadMoreBtn.parentElement.classList.add('d-none');
            }
        }

    } catch (e) {
        console.error("Search error:", e);
        resultsDiv.innerHTML = `<div class="col-12 text-center py-5 text-danger"><p>Error connecting to search service.</p><small class="text-muted">${e.message}</small></div>`;
    }
}

async function loadMoreJobs() {
    const queryInput = document.getElementById('job-search-input');
    const locationSelect = document.getElementById('search-city-filter');
    const loadMoreBtn = document.getElementById('btn-load-more');

    if (!loadMoreBtn) return;

    currentSearchOffset += SEARCH_LIMIT;
    const query = queryInput ? queryInput.value : '';
    const location = locationSelect ? locationSelect.value : 'All Locations';

    const originalText = loadMoreBtn.innerHTML;
    loadMoreBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Loading...';
    loadMoreBtn.disabled = true;

    try {
        const expArr = [];
        const expIds = ['exp-intern', 'exp-junior', 'exp-senior', 'exp-lead'];
        expIds.forEach(id => { if (document.getElementById(id)?.checked) expArr.push(id.replace('exp-', '')); });
        const expParam = expArr.join(',');

        const typeArr = [];
        const typeIds = ['type-full', 'type-part', 'type-remote', 'type-contract'];
        typeIds.forEach(id => { if (document.getElementById(id)?.checked) typeArr.push(id.replace('type-', '')); });
        const typeParam = typeArr.join(',');

        const minSalary = document.getElementById('search-salary-range')?.value || 0;

        const url = `/api/search?q=${encodeURIComponent(query)}&location=${encodeURIComponent(location)}&offset=${currentSearchOffset}&limit=${SEARCH_LIMIT}&exp=${expParam}&type=${typeParam}&min_salary=${minSalary}&sort=${currentSortOrder}`;
        const response = await fetch(url);
        const data = await response.json();

        renderJobsBatch(data.jobs);

        if (!data.has_more) {
            loadMoreBtn.parentElement.classList.add('d-none');
        }
    } catch (e) {
        showToast('Error', 'Failed to load more jobs', 'danger');
    } finally {
        loadMoreBtn.innerHTML = originalText;
        loadMoreBtn.disabled = false;
    }
}

function renderJobsBatch(jobs) {
    const resultsDiv = document.getElementById('searchResults');
    if (!resultsDiv) return;

    jobs.forEach(job => {
        const card = `
            <div class="col-md-6 mb-4">
                <div class="card h-100 border-0 shadow-sm rounded-4 hover-lift">
                    <div class="card-body p-4 d-flex flex-column">
                        <div class="d-flex justify-content-between mb-3">
                            <span class="badge bg-primary-soft text-primary rounded-pill px-3">${job.type}</span>
                            <span class="text-muted small"><i class="bi bi-geo-alt me-1"></i>${job.location}</span>
                        </div>
                        <h5 class="fw-bold mb-1">${job.title}</h5>
                        <p class="text-muted small mb-3">${job.company}</p>
                        <div class="d-flex justify-content-between align-items-center mt-auto">
                            <div class="text-primary fw-bold">${job.salary}</div>
                            <div class="d-flex flex-column gap-2" style="min-width: 120px;">
                                <a href="/job-detail/${job.id}" class="btn btn-sm btn-outline-primary rounded-pill px-3 w-100">
                                    <i class="bi bi-info-circle me-1"></i>Details
                                </a>
                                <button class="btn btn-sm btn-light rounded-pill px-3 w-100 track-btn" 
                                    data-id="${job.id}" 
                                    data-title="${escapeHtml(job.title)}" 
                                    data-company="${escapeHtml(job.company)}" 
                                    data-loc="${escapeHtml(job.location)}" 
                                    data-url="${job.url || ''}">
                                    <i class="bi bi-bookmark-plus me-1"></i>Track
                                </button>
                                <a href="${job.url}" target="_blank" class="btn btn-sm btn-primary rounded-pill px-3 w-100">
                                    <i class="bi bi-box-arrow-up-right me-1"></i>Apply
                                </a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        resultsDiv.insertAdjacentHTML('beforeend', card);
    });
}

function resetSearchFilters() {
    const queryInput = document.getElementById('job-search-input');
    const locationSelect = document.getElementById('search-city-filter');
    const salaryRange = document.getElementById('search-salary-range');
    const expChecks = ['exp-intern', 'exp-junior', 'exp-senior', 'exp-lead'];
    const typeChecks = ['type-full', 'type-part', 'type-remote', 'type-contract'];

    if (queryInput) queryInput.value = '';
    if (locationSelect) locationSelect.selectedIndex = 0;
    if (salaryRange) {
        salaryRange.value = 0;
        document.getElementById('search-salary-val').textContent = '$0k+';
    }
    expChecks.forEach(id => {
        const cb = document.getElementById(id);
        if (cb) cb.checked = true; // Check all by default for "all" results
    });
    typeChecks.forEach(id => {
        const cb = document.getElementById(id);
        if (cb) cb.checked = true; // Check all by default
    });

    handleJobSearch();
}

// Initialize Search on startup if elements exist
document.addEventListener('DOMContentLoaded', () => {
    const searchInput = document.getElementById('job-search-input');
    if (searchInput) {
        // Initial search to populate
        handleJobSearch();

        // Enter key listener
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') handleJobSearch();
        });
    }
});

/**
 * Enhanced Skills Profile rendering for skills_page
 */
async function loadEnhancedSkillsProfile() {
    const container = document.getElementById('skillsProfile');
    if (!container) return;

    try {
        const response = await fetch('/api/cv-full');
        const data = await response.json();

        if (!data.active) {
            container.innerHTML = `
                <div class="sp-empty sp-fade-in">
                    <div class="sp-empty-icon">
                        <i class="bi bi-cloud-arrow-up"></i>
                    </div>
                    <h2 class="sp-empty-title">No Skills Profile Yet</h2>
                    <p class="sp-empty-text">Upload and analyze your CV to unlock your personalized skills profile with AI-powered insights.</p>
                    <a href="/upload_page" class="sp-empty-btn">
                        <i class="bi bi-upload"></i> Upload Your CV
                    </a>
                </div>
            `;
            return;
        }

        const skills = data.detailed_skills || [];
        const coreSkills = skills.filter(s => s.is_core);
        const otherSkills = skills.filter(s => !s.is_core);
        const avgProb = skills.length > 0 ? Math.round(skills.reduce((s, sk) => s + sk.prob, 0) / skills.length) : 0;

        // Confidence distribution
        const highConf = skills.filter(s => s.prob >= 70).length;
        const medConf = skills.filter(s => s.prob >= 40 && s.prob < 70).length;
        const lowConf = skills.filter(s => s.prob < 40).length;
        const total = skills.length || 1;

        // Growth suggestions
        const growthSuggestions = _spGenerateGrowth(skills, data.role);

        function _spRadial(prob, type) {
            const r = 18, circ = 2 * Math.PI * r;
            const offset = circ - (prob / 100) * circ;
            const gradId = type === 'core' ? 'gradCore' : 'gradSupport';
            const barClass = type === 'core' ? 'sp-radial-bar-core' : 'sp-radial-bar-support';
            return `
                <div class="sp-radial">
                    <svg viewBox="0 0 44 44">
                        <circle class="sp-radial-track" cx="22" cy="22" r="${r}"/>
                        <circle class="${barClass} sp-radial-bar" cx="22" cy="22" r="${r}"
                            stroke-dasharray="${circ}" stroke-dashoffset="${offset}"
                            style="stroke: url(#${gradId})"/>
                    </svg>
                    <span class="sp-radial-value">${Math.round(prob)}%</span>
                </div>`;
        }

        function _spCard(skill, type, idx) {
            const tagClass = type === 'core' ? 'sp-tag-core' : 'sp-tag-support';
            const tagText = type === 'core' ? '★ Core' : '◆ Support';
            const cardClass = type === 'core' ? 'sp-card-core' : 'sp-card-support';
            const progressClass = type === 'core' ? 'sp-progress-core' : 'sp-progress-support';
            return `
                <div class="sp-skill-card ${cardClass} sp-fade-in" style="animation-delay: ${idx * 0.05}s">
                    ${_spRadial(skill.prob, type)}
                    <div class="sp-skill-body">
                        <div class="sp-skill-name">${escapeHtml(skill.name)}</div>
                        <span class="sp-skill-tag ${tagClass}">${tagText}</span>
                        <div class="sp-progress-track">
                            <div class="sp-progress-fill ${progressClass}" style="width: ${skill.prob}%"></div>
                        </div>
                    </div>
                </div>`;
        }

        let html = `
            <!-- Hero -->
            <div class="sp-hero sp-fade-in">
                <div class="sp-hero-content">
                    <span class="sp-hero-badge"><i class="bi bi-cpu"></i> AI Professional Profile</span>
                    <h1 class="sp-hero-title">${escapeHtml(data.role || 'Professional')}</h1>
                    <div class="sp-hero-meta">
                        ${data.city ? `<span class="sp-hero-meta-item"><i class="bi bi-geo-alt-fill"></i>${escapeHtml(data.city)}</span>` : ''}
                        ${data.email ? `<span class="sp-hero-meta-item"><i class="bi bi-envelope-fill"></i>${escapeHtml(data.email)}</span>` : ''}
                        ${data.filename ? `<span class="sp-hero-meta-item"><i class="bi bi-file-earmark-pdf-fill"></i>${escapeHtml(data.filename)}</span>` : ''}
                    </div>
                    <div class="sp-stats-row">
                        <div class="sp-stat-card">
                            <div class="sp-stat-value">${data.skills_count}</div>
                            <div class="sp-stat-label">Total Skills</div>
                        </div>
                        <div class="sp-stat-card">
                            <div class="sp-stat-value">${data.core_skills_count}</div>
                            <div class="sp-stat-label">Core Skills</div>
                        </div>
                        <div class="sp-stat-card">
                            <div class="sp-stat-value">${avgProb}%</div>
                            <div class="sp-stat-label">Avg. Confidence</div>
                        </div>
                        <div class="sp-stat-card">
                            <div class="sp-stat-value">${otherSkills.length}</div>
                            <div class="sp-stat-label">Supporting</div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Actions -->
            <div class="sp-actions sp-fade-in" style="animation-delay: 0.1s">
                <a href="/results-page" class="sp-action-btn sp-action-primary">
                    <i class="bi bi-briefcase-fill"></i> View Matched Jobs
                </a>
                <a href="/interview-page" class="sp-action-btn sp-action-success">
                    <i class="bi bi-chat-dots-fill"></i> Mock Interview
                </a>
                <a href="/upload_page" class="sp-action-btn sp-action-outline">
                    <i class="bi bi-arrow-repeat"></i> Re-upload CV
                </a>
            </div>

            <!-- Confidence Breakdown -->
            <div class="sp-confidence-bar-wrap sp-fade-in" style="animation-delay: 0.15s">
                <div class="sp-conf-header">
                    <span class="sp-conf-title"><i class="bi bi-bar-chart-fill me-2"></i>Confidence Distribution</span>
                    <span class="sp-conf-avg">Avg: ${avgProb}%</span>
                </div>
                <div class="sp-conf-breakdown">
                    <div class="sp-conf-seg" style="width: ${(highConf / total) * 100}%; background: linear-gradient(90deg, #10b981, #059669);"></div>
                    <div class="sp-conf-seg" style="width: ${(medConf / total) * 100}%; background: linear-gradient(90deg, #f59e0b, #d97706);"></div>
                    <div class="sp-conf-seg" style="width: ${(lowConf / total) * 100}%; background: linear-gradient(90deg, #ef4444, #dc2626);"></div>
                </div>
                <div class="sp-conf-legend">
                    <span class="sp-conf-legend-item"><span class="sp-conf-dot" style="background:#10b981"></span> High ≥70% (${highConf})</span>
                    <span class="sp-conf-legend-item"><span class="sp-conf-dot" style="background:#f59e0b"></span> Medium 40-69% (${medConf})</span>
                    <span class="sp-conf-legend-item"><span class="sp-conf-dot" style="background:#ef4444"></span> Low <40% (${lowConf})</span>
                </div>
            </div>

            <!-- Core Skills -->
            <div class="sp-section sp-fade-in" style="animation-delay: 0.2s">
                <div class="sp-section-header">
                    <div class="sp-section-icon sp-section-icon-core"><i class="bi bi-star-fill"></i></div>
                    <h3 class="sp-section-title">Core Skills</h3>
                    <span class="sp-section-count">${coreSkills.length}</span>
                </div>
                <div class="sp-skill-grid">
                    ${coreSkills.length > 0
                        ? coreSkills.map((s, i) => _spCard(s, 'core', i)).join('')
                        : '<p style="color: var(--text-muted); padding: 1rem;">No core skills detected yet.</p>'
                    }
                </div>
            </div>

            <!-- Supporting Skills -->
            <div class="sp-section sp-fade-in" style="animation-delay: 0.25s">
                <div class="sp-section-header">
                    <div class="sp-section-icon sp-section-icon-support"><i class="bi bi-lightning-charge-fill"></i></div>
                    <h3 class="sp-section-title">Supporting Skills</h3>
                    <span class="sp-section-count">${otherSkills.length}</span>
                </div>
                <div class="sp-skill-grid">
                    ${otherSkills.length > 0
                        ? otherSkills.map((s, i) => _spCard(s, 'support', i)).join('')
                        : '<p style="color: var(--text-muted); padding: 1rem;">No supporting skills detected yet.</p>'
                    }
                </div>
            </div>

            <!-- Growth Suggestions -->
            ${growthSuggestions.length > 0 ? `
            <div class="sp-section sp-fade-in" style="animation-delay: 0.3s">
                <div class="sp-section-header">
                    <div class="sp-section-icon sp-section-icon-growth"><i class="bi bi-graph-up-arrow"></i></div>
                    <h3 class="sp-section-title">Growth Suggestions</h3>
                    <span class="sp-section-count">${growthSuggestions.length}</span>
                </div>
                <div class="sp-skill-grid">
                    ${growthSuggestions.map((s, i) => `
                        <div class="sp-growth-card sp-fade-in" style="animation-delay: ${0.3 + i * 0.05}s">
                            <div class="sp-growth-icon"><i class="bi bi-plus-lg"></i></div>
                            <div>
                                <div class="sp-growth-name">${escapeHtml(s)}</div>
                                <div class="sp-growth-desc">Recommended for your role</div>
                            </div>
                            <span class="sp-growth-badge">Suggested</span>
                        </div>
                    `).join('')}
                </div>
            </div>
            ` : ''}
        `;

        container.innerHTML = html;

    } catch (error) {
        console.error("Failed to load skills profile:", error);
        container.innerHTML = `
            <div class="sp-empty sp-fade-in">
                <div class="sp-empty-icon" style="background: linear-gradient(135deg, rgba(239,68,68,0.1), rgba(220,38,38,0.1));">
                    <i class="bi bi-exclamation-triangle" style="color: #ef4444;"></i>
                </div>
                <h2 class="sp-empty-title">Failed to Load</h2>
                <p class="sp-empty-text">There was an error loading your skills profile. Please try refreshing the page.</p>
                <button class="sp-empty-btn" onclick="location.reload()">
                    <i class="bi bi-arrow-clockwise"></i> Retry
                </button>
            </div>`;
    }
}

function _spGenerateGrowth(currentSkills, role) {
    const currentNames = new Set(currentSkills.map(s => s.name.toLowerCase()));
    const normalizedRole = (role || '').toLowerCase();
    let suggestions = [];

    if (normalizedRole.includes('sales') || normalizedRole.includes('bán hàng') || normalizedRole.includes('business development')) {
        suggestions = ['CRM', 'Lead Generation', 'Negotiation', 'Customer Relationship Management', 'Sales Forecasting', 'Communication', 'Market Research', 'Presentation Skills'];
    } else if (normalizedRole.includes('account') || normalizedRole.includes('finance') || normalizedRole.includes('tài chính') || normalizedRole.includes('kế toán')) {
        suggestions = ['Excel', 'Financial Reporting', 'Budgeting', 'Accounting Software', 'Compliance', 'Audit', 'Financial Analysis', 'Cost Analysis'];
    } else if (normalizedRole.includes('developer') || normalizedRole.includes('engineer') || normalizedRole.includes('programmer') || normalizedRole.includes('devops') || normalizedRole.includes('cntt')) {
        suggestions = ['Cloud Computing', 'Docker', 'Kubernetes', 'CI/CD', 'API Development', 'Microservices', 'System Design', 'Machine Learning'];
    } else if (normalizedRole.includes('marketing') || normalizedRole.includes('thị trường')) {
        suggestions = ['Digital Marketing', 'SEO', 'Content Marketing', 'Social Media Marketing', 'Analytics', 'Google Analytics', 'A/B Testing', 'Brand Strategy'];
    } else if (normalizedRole.includes('hr') || normalizedRole.includes('nhân sự')) {
        suggestions = ['Recruitment', 'Employee Relations', 'Performance Management', 'Payroll', 'Training & Development', 'HRIS', 'Labor Laws', 'Conflict Resolution'];
    } else if (normalizedRole.includes('manager') || normalizedRole.includes('lead') || normalizedRole.includes('director') || normalizedRole.includes('quản lý')) {
        suggestions = ['Project Management', 'Team Leadership', 'Strategic Planning', 'Decision Making', 'Mentoring', 'Budget Management', 'Risk Management', 'Agile Methodology'];
    } else {
        suggestions = ['Communication', 'Problem Solving', 'Project Management', 'Excel', 'Time Management', 'Leadership', 'Teamwork', 'Data Analysis'];
    }

    return suggestions.filter(s => !currentNames.has(s.toLowerCase())).slice(0, 6);
}
