# Sharing the app with a tester

The first external tester could not open the app from the link he was sent,
while the same link worked on the owner's phone. This document records why, and
what to send instead. Both findings were reproduced against the live project on
2026-09-16 and corrected on 2026-09-18.

## The cause: the link was behind a login wall

`https://expo.dev/accounts/lucaszhang123/projects/foodtaste-ai/updates/<id>` is a
page on a **private** Expo project. An unauthenticated request is redirected:

```console
$ curl -s -i https://expo.dev/accounts/lucaszhang123/projects/foodtaste-ai/updates | grep -i ^location
location: /login?redirect_uri=%2Faccounts%2Flucaszhang123%2Fprojects%2Ffoodtaste-ai%2Fupdates&account_name_hint=lucaszhang123
```

The owner is signed in, so the page renders and its QR code works. Anyone else
lands on a sign-in form and never reaches the QR. That is the whole bug.

## What is NOT the cause: Expo Go's runtime version

An earlier version of this document claimed Expo Go could not load these updates
at all. That was wrong, and worth spelling out because the measurement behind it
was correct while the conclusion was not.

Expo Go identifies itself with the runtime version `exposdk:57.0.0`, and every
update here is published under `runtimeVersion` `0.1.0` (the `appVersion`
policy). So **channel-based** resolution really does return nothing to Expo Go:

```console
$ H='-H expo-channel-name:production -H expo-protocol-version:1 -H expo-platform:ios'
$ curl -s -o /dev/null -w '%{http_code}\n' -H 'expo-runtime-version: exposdk:57.0.0' $H \
    https://u.expo.dev/381c55fd-2682-4dd8-951a-9c7d675f138c
204
```

But that is not the path the dashboard QR uses. It links to a **specific update
permalink**, which addresses one published update directly and does not
negotiate on runtime version at all:

```console
$ curl -s -o /dev/null -w '%{http_code}\n' -H 'expo-platform: ios' \
    -H 'expo-runtime-version: exposdk:57.0.0' -H 'expo-protocol-version: 1' \
    https://u.expo.dev/update/01a02394-8987-7a77-be4d-3e00e40ab093
200
```

200, with a full manifest, for the runtime version Expo Go actually sends. The
same holds on Android. Expo Go loads these updates fine.

The lesson for future debugging: a 204 from the channel endpoint does not mean
Expo Go is locked out, because the sharing flow does not use that endpoint.

## What to send

Both of these are public, need no Expo account, and cost nothing.

**A QR page anyone can open** — the update group, so it serves both platforms:

```
https://qr.expo.dev/eas-update?projectId=381c55fd-2682-4dd8-951a-9c7d675f138c&groupId=<group-id>&slug=foodtaste-ai&host=u.expo.dev
```

**Or the deep link for one platform**, pasted into the phone's browser:

```
exp://u.expo.dev/update/<update-id>
```

`eas update:list --branch production` prints the group id; the per-platform
update ids come from `eas branch:view production` or the JSON form of
`update:list`. The tester needs Expo Go installed, nothing else.

Never send an `expo.dev/accounts/...` URL to someone outside the Expo account.

## Publishing a new snapshot

```bash
cd apps/mobile
rm -rf /tmp/metro-cache dist .expo   # Metro's export cache does not key on env changes
npx eas-cli update --branch production --environment production --message "<what changed>"
```

Each publish prints a new update group. Share the new QR link; old links keep
serving their original snapshot, which is useful for pinning a tester to a known
build but means a tester on an old link never sees new work.

## Keep the project on the SDK Expo Go ships

Expo Go bundles one SDK at a time. A bundle built for a different SDK will not
run in it, whatever the link says — a separate failure from the login wall above,
and it presents as the app refusing to load rather than as a sign-in page.

The project was on SDK 54 while installed copies of Expo Go had moved to SDK 57;
it was upgraded on 2026-09-18. When Expo Go moves again, the project follows:

```bash
cd apps/mobile
npx expo install expo@^<next>.0.0 --fix
npx expo-doctor@latest
npm run typecheck && npm test
npx expo export --platform ios --platform android   # proves the bundle builds
```

Then publish a new update and send the new link. Testers on an old link stay on
the old bundle and will hit the SDK mismatch.

## Prerequisite: the API must be reachable

`apps/mobile/.env.production` points the bundle at `http://16.145.162.219:8000`,
plain HTTP. It works from Expo Go. Two consequences worth tracking:

- An HTTPS web build could not call it — browsers block mixed content.
- Credentials and meal data cross the network unencrypted. Fine for a closed
  demo, not for real testers' data. Tracked in `docs/RISK_REGISTER.md`.

```bash
curl -s -m 10 http://16.145.162.219:8000/health   # expect {"status":"ok"}
```

## When a build is genuinely needed

Not for this. An `eas build --profile preview` internal-distribution build is the
right answer when the app gains native modules Expo Go does not bundle, or when
testers should have a real installed app rather than Expo Go. Android produces an
APK anyone can install from a link; iOS needs a paid Apple Developer membership
for ad hoc or TestFlight. `eas.json` carries the profiles and channels for that
day, but it is not required to share the app today.
