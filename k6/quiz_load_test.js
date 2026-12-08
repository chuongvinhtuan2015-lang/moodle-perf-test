import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = 'http://localhost:8088';
const QUIZ_CMID = '2';

export const options = {
  stages: [
    { duration: '20s', target: 50 },
    { duration: '30s', target: 150 },
    { duration: '1m',  target: 150 },
    { duration: '15s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.05'],
    http_req_duration: ['p(95)<3000'],
  },
};

export default function () {
  const studentId = ((__VU - 1) % 200) + 1;
  const username = `student${studentId}`;
  const password = 'Student123!';

  // 1. Lấy logintoken
  let res = http.get(`${BASE_URL}/login/index.php`);
  if (!res || !res.body) return;
  const tokenMatch = res.body.match(/name="logintoken"\s+value="([^"]+)"/);
  if (!tokenMatch) return;

  // 2. Đăng nhập
  res = http.post(`${BASE_URL}/login/index.php`, {
    anchor: '',
    logintoken: tokenMatch[1],
    username: username,
    password: password,
  });
  if (!res || !res.body) return;

  const loggedIn = check(res, {
    '1. Dang nhap thanh cong': (r) => r.status === 200 && (r.body.includes('sesskey') || r.body.includes('Logout')),
  });
  if (!loggedIn) return;

  sleep(0.5);

  // 3. Mở trang Quiz & bóc tách sesskey
  res = http.get(`${BASE_URL}/mod/quiz/view.php?id=${QUIZ_CMID}`);
  if (!res || !res.body) return;

  const sesskeyMatch = res.body.match(/"sesskey"\s*:\s*"([^"]+)"/) || res.body.match(/sesskey=([a-zA-Z0-9]+)/);
  if (!sesskeyMatch) return;
  const sesskey = sesskeyMatch[1];

  // 4. Bắt đầu lượt thi (kèm tham số form Moodle 5.x)
  res = http.post(`${BASE_URL}/mod/quiz/startattempt.php`, {
    cmid: QUIZ_CMID,
    sesskey: sesskey,
    _qf__mod_quiz_form_preflight_check_form: '1',
  });
  if (!res || !res.body) return;

  const attemptMatch = res.url.match(/attempt=(\d+)/) || res.body.match(/name="attempt"\s+value="(\d+)"/);
  const started = check(res, {
    '2. Mo de thi thanh cong': (r) => attemptMatch !== null,
  });
  if (!started) {
    // In ra tiêu đề trang nếu lỗi ở chế độ chạy thử 1 VU để dễ bắt bệnh
    if (__VU === 1 && __ITER === 0) {
      const titleMatch = res.body.match(/<title>([^<]+)<\/title>/);
      console.log('DEBUG Step 2 URL:', res.url, '| Title:', titleMatch ? titleMatch[1] : 'N/A');
    }
    return;
  }
  const attemptId = attemptMatch[1];

  // 5. Trả lời lần lượt các câu hỏi
  let currentPage = 0;
  let hasNext = true;

  while (hasNext && currentPage < 15) {
    if (!res || !res.body) break;
    const answerNameMatch = res.body.match(/name="(q\d+:\d+_answer)"/);
    const seqCheckMatch = res.body.match(/name="(q\d+:\d+_:sequencecheck)"\s+value="(\d+)"/);
    const slotsMatch = res.body.match(/name="slots"\s+value="([^"]+)"/);
    const nextPageMatch = res.body.match(/name="nextpage"\s+value="(-?\d+)"/);

    if (!answerNameMatch || !seqCheckMatch || !slotsMatch) break;

    const nextPageVal = nextPageMatch ? nextPageMatch[1] : '-1';
    let payload = {
      attempt: attemptId,
      thispage: currentPage.toString(),
      nextpage: nextPageVal,
      timeup: '0',
      mdlscrollto: '',
      slots: slotsMatch[1],
      sesskey: sesskey,
    };
    payload[answerNameMatch[1]] = '0';
    payload[seqCheckMatch[1]] = seqCheckMatch[2];

    sleep(1);

    res = http.post(`${BASE_URL}/mod/quiz/processattempt.php?cmid=${QUIZ_CMID}`, payload);
    if (!res || !res.body) break;

    check(res, {
      '3. Luu dap an & chuyen trang': (r) => r.status === 200,
    });

    if (nextPageVal === '-1' || res.url.includes('summary.php')) {
      hasNext = false;
    } else {
      currentPage++;
    }
  }

  // 6. Nộp bài hoàn tất
  sleep(0.5);
  res = http.post(`${BASE_URL}/mod/quiz/processattempt.php?cmid=${QUIZ_CMID}`, {
    attempt: attemptId,
    finishattempt: '1',
    timeup: '0',
    slots: '',
    cmid: QUIZ_CMID,
    sesskey: sesskey,
  });
  if (!res || !res.body) return;

  check(res, {
    '4. Nop bai hoan tat': (r) => r.status === 200 && r.url.includes('review.php'),
  });

  sleep(1);
}