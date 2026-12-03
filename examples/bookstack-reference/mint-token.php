<?php

use BookStack\Api\ApiToken;
use BookStack\Users\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;

require 'vendor/autoload.php';
$app = require 'bootstrap/app.php';
$app->make(Kernel::class)->bootstrap();

$email = getenv('BOOKSTACK_FIXTURE_EMAIL');
if (!in_array($email, ['admin@admin.com', 'editor@example.test', 'reader@example.test'], true)) {
    fwrite(STDERR, "Use an account from the local BookStack fixture.\n");
    exit(1);
}

$user = User::query()->where('email', $email)->firstOrFail();
$secret = Str::random(32);
$token = new ApiToken();
$token->forceFill([
    'name' => 'Migration Book Lab',
    'token_id' => Str::random(32),
    'secret' => Hash::make($secret),
    'user_id' => $user->id,
    'expires_at' => now()->addDays(2)->toDateString(),
])->save();

echo $token->token_id, ':', $secret, PHP_EOL;
