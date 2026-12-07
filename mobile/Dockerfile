FROM reactnativecommunity/react-native-android:v22.0

WORKDIR /app
ENV CI=1

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npx expo prebuild --platform android --clean
RUN cd android && ./gradlew assembleRelease --no-daemon

CMD ["sh", "-c", "cp android/app/build/outputs/apk/release/app-release.apk /artifacts/area.apk"]