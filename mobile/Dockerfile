# The image exists only for linux/amd64: docker-compose.yml forces that platform, so Macs with
# Apple Silicon build it under emulation.
FROM reactnativecommunity/react-native-android:v22.0

# react-native-android image may not come with ndk installed
# depending on system (e.g. x86_64 Linux)
RUN yes | sdkmanager --licenses && \
    sdkmanager --install "ndk;28.2.13676358"

# Android architectures to build: arm64-v8a for phones and emulators on Apple Silicon, x86_64 for
# emulators on x86_64 machines. Each architecture compiles the native libraries once more.
ARG ANDROID_ABIS=arm64-v8a,x86_64
# Parallel Gradle workers. More workers build faster but need more memory, especially under
# emulation, where four architectures on twelve workers ran out of 12 GB.
ARG GRADLE_WORKERS=4

WORKDIR /app
ENV CI=1

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npx expo prebuild --platform android --clean
RUN cd android && ./gradlew assembleRelease --no-daemon \
    --max-workers="${GRADLE_WORKERS}" \
    -PreactNativeArchitectures="${ANDROID_ABIS}"

CMD ["sh", "-c", "cp android/app/build/outputs/apk/release/app-release.apk /artifacts/area.apk"]
