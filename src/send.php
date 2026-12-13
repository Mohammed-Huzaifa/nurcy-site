<?php
// Nurcy website form handler (complaint, contact, hospital enquiry).
// Emails the message to the Nurcy team. No database. Recipients come from
// send-config.php, which build.py writes from its CONFIG.
declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');

function reply(int $code, array $body): void {
    http_response_code($code);
    echo json_encode($body);
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') reply(405, ['error' => 'Method not allowed.']);

$cfg = require __DIR__ . '/send-config.php';
$fallback = 'We couldn\'t send this just now. Please email ' . $cfg['grievance_email'] . '.';

function field(string $key, int $max): string {
    $v = trim((string)($_POST[$key] ?? ''));
    $v = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u', '', $v) ?? '';
    return mb_substr($v, 0, $max);
}
// Header-safe: no line breaks in anything that goes into a mail header.
function oneLine(string $v): string { return trim(preg_replace('/[\r\n]+/', ' ', $v) ?? ''); }

// Bots fill the hidden field. Pretend it worked.
if (field('website', 200) !== '') reply(200, ['ok' => true, 'reference' => 'NW-000000-0000']);

$kind = field('kind', 20);
$kinds = ['complaint' => 'Complaint', 'contact' => 'Contact', 'partner' => 'Hospital enquiry'];
if (!isset($kinds[$kind])) reply(400, ['error' => 'Something went wrong. Please refresh and try again.']);

$complaintCats = ['booking' => 'A booking or cancellation', 'payment' => 'A payment or receipt', 'refund' => 'A refund',
    'conduct' => 'Conduct of a nurse or hospital staff', 'clinical' => 'The care given during a visit',
    'safety' => 'A safety concern during or after a visit', 'privacy' => 'My personal data or privacy',
    'app' => 'The app or website', 'other' => 'Something else'];
$contactTopics = ['question' => 'A question about Nurcy', 'app_help' => 'Help with the app', 'feedback' => 'Feedback or a suggestion',
    'media' => 'Press or media', 'careers' => 'Working with Nurcy', 'other' => 'Something else'];

$name = oneLine(field('name', 120));
$phone = preg_replace('/\D/', '', field('phone', 20)) ?? '';
if (strlen($phone) === 12 && str_starts_with($phone, '91')) $phone = substr($phone, 2);
if (strlen($phone) === 11 && str_starts_with($phone, '0')) $phone = substr($phone, 1);
$email = strtolower(oneLine(field('email', 200)));
$org = oneLine(field('organisation', 200));
$booking = strtoupper(oneLine(field('booking', 30)));
$category = field('category', 40);
$message = field('message', 4000);
$consent = ($_POST['consent'] ?? '') === 'on';

$errors = [];
if ($name === '') $errors['name'] = 'Please enter your name.';
if ($phone !== '' && !preg_match('/^[6-9]\d{9}$/', $phone)) $errors['phone'] = 'Enter a 10-digit Indian mobile number.';
if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) $errors['email'] = 'Enter a valid email address.';
if ($phone === '' && $email === '') $errors['phone'] = 'Give a mobile number or email so we can reply.';
if ($kind === 'complaint') {
    if ($phone === '') $errors['phone'] = 'We need a mobile number to follow up on a complaint.';
    if (!isset($complaintCats[$category])) $errors['category'] = 'Choose what your complaint is about.';
    if ($booking !== '' && !preg_match('/^[A-Z]{2}-\d{3,10}$/', $booking)) $errors['booking'] = 'Booking numbers look like NC-1001.';
}
if ($kind === 'contact' && !isset($contactTopics[$category])) $errors['category'] = 'Choose a topic.';
if ($kind === 'partner' && $org === '') $errors['organisation'] = 'Enter the hospital\'s name.';
if (mb_strlen($message) < 10) $errors['message'] = 'Tell us a little more (at least 10 characters).';
if (!$consent) $errors['consent'] = 'Please agree so we can use these details to reply.';
if ($errors) reply(422, ['error' => 'Please check the highlighted fields.', 'fields' => $errors]);

// Rate limit: 5 messages per hour per connection. Stored as a salted hash, never the IP itself.
$ip = $_SERVER['REMOTE_ADDR'] ?? '';
$bucketDir = sys_get_temp_dir() . '/nurcy-forms';
@mkdir($bucketDir, 0700, true);
$bucket = $bucketDir . '/' . hash('sha256', 'nurcy:' . $ip . ':' . __DIR__);
$now = time();
$hits = array_filter(array_map('intval', @file($bucket, FILE_IGNORE_NEW_LINES) ?: []), fn($t) => $t > $now - 3600);
if (count($hits) >= 5) reply(429, ['error' => 'You\'ve sent several messages in the last hour. Please wait a while, or email ' . $cfg['grievance_email'] . '.']);
$hits[] = $now;
@file_put_contents($bucket, implode("\n", $hits), LOCK_EX);

$prefix = ['complaint' => 'CM', 'contact' => 'NW', 'partner' => 'NH'][$kind];
$tz = new DateTimeZone('Asia/Kolkata');
$at = new DateTimeImmutable('now', $tz);
$reference = $prefix . '-' . $at->format('ymd') . '-' . str_pad((string)random_int(0, 9999), 4, '0', STR_PAD_LEFT);
$catLabel = $kind === 'complaint' ? ($complaintCats[$category] ?? '') : ($kind === 'contact' ? ($contactTopics[$category] ?? '') : '');
$urgent = $kind === 'complaint' && $category === 'safety';

$lines = [
    $kinds[$kind] . ' ' . $reference . ($urgent ? '  *** URGENT: SAFETY CONCERN ***' : ''),
    'Received: ' . $at->format('d M Y, g:i a') . ' IST',
    '',
    'Name: ' . $name,
    'Mobile: ' . ($phone !== '' ? '+91 ' . $phone : '-'),
    'Email: ' . ($email !== '' ? $email : '-'),
];
if ($org !== '') $lines[] = 'Hospital: ' . $org;
if ($catLabel !== '') $lines[] = ($kind === 'complaint' ? 'About: ' : 'Topic: ') . $catLabel;
if ($booking !== '') $lines[] = 'Booking: ' . $booking;
$lines[] = '';
$lines[] = 'Message:';
$lines[] = $message;
if ($kind === 'complaint') {
    $lines[] = '';
    $lines[] = 'Grievance policy: acknowledge by ' . $at->modify('+24 hours')->format('d M Y, g:i a') . ', resolve by ' . $at->modify('+15 days')->format('d M Y') . '.';
}
$lines[] = '';
$lines[] = 'Sent from the form at ' . $cfg['site_url'] . '. The sender agreed to be contacted about this message.';

$from = $cfg['from'];
$headers = [
    'From: Nurcy website <' . $from . '>',
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'Content-Transfer-Encoding: 8bit',
];
if ($email !== '') $headers[] = 'Reply-To: ' . $name . ' <' . $email . '>';
$subject = ($urgent ? '[URGENT] ' : '') . '[' . $kinds[$kind] . '] ' . $reference . ' · ' . $name;
$encSubject = '=?UTF-8?B?' . base64_encode($subject) . '?=';
$body = implode("\r\n", $lines);

$sent = false;
foreach (array_filter([$cfg['to'], $cfg['copy_to']]) as $to) {
    $sent = @mail($to, $encSubject, $body, implode("\r\n", $headers), '-f' . $from) || $sent;
}
if (!$sent) reply(502, ['error' => $fallback]);

// A copy for the person who wrote in, so they have their reference.
if ($email !== '' && $kind === 'complaint') {
    $ack = [
        'Hello ' . $name . ',',
        '',
        'We have received your complaint. Your reference is ' . $reference . '.',
        'We will acknowledge it within 24 hours and aim to resolve it within 15 days.',
        '',
        'What you told us:',
        $message,
        '',
        'If someone is unwell right now, please call 112, or 108 for an ambulance.',
        '',
        'Nurcy Grievance Officer',
        $cfg['grievance_email'],
    ];
    $ackHeaders = [
        'From: Nurcy <' . $from . '>',
        'Reply-To: ' . $cfg['grievance_email'],
        'MIME-Version: 1.0',
        'Content-Type: text/plain; charset=UTF-8',
        'Content-Transfer-Encoding: 8bit',
    ];
    @mail($email, '=?UTF-8?B?' . base64_encode('Your Nurcy complaint ' . $reference) . '?=', implode("\r\n", $ack), implode("\r\n", $ackHeaders), '-f' . $from);
}

reply(200, ['ok' => true, 'reference' => $reference]);
