// Language translations
const translations = {
    en: {
      // Legacy notice and Pawchive Downloader
      legacyBadge: "Legacy",
      legacyBanner: "KemonoDownloader 5.16.0 is the final release. Meet its successor, <strong>Pawchive Downloader</strong>",
      pawchiveKicker: "The successor",
      pawchiveTitle: "Meet Pawchive Downloader",
      pawchiveLead: "KemonoDownloader is now a legacy project: 5.16.0 is its final release. Pawchive Downloader was rebuilt from scratch as a native app for Windows, macOS, Linux and Android, and downloads from Pawchive, Kemono and Coomer, with much more.",
      pawchivePoint1: "<i class=\"fas fa-feather\"></i> About 6 MB instead of 54 to 82 MB",
      pawchivePoint2: "<i class=\"fas fa-link\"></i> Downloads the Mega, Google Drive, Dropbox, Pixeldrain, GoFile and MediaFire links that posts share",
      pawchivePoint3: "<i class=\"fas fa-redo\"></i> Resumes interrupted downloads and checks every file's SHA-256",
      pawchivePoint4: "<i class=\"fas fa-server\"></i> Notices dead media servers and offers thumbnails or a later retry",
      pawchivePoint5: "<i class=\"fas fa-bell\"></i> Creator search, a watchlist with notifications, the tray and 9 languages",
      pawchivePoint6: "<i class=\"fas fa-images\"></i> An offline Library of everything you downloaded, and a browser extension that hands downloads to the app",
      pawchiveGithub: "Pawchive Downloader on GitHub",
      pawchiveNote: "KemonoDownloader stays available and open source, but new features and site updates now go into Pawchive Downloader. <a href=\"https://github.com/VoxDroid/KemonoDownloader#moving-to-pawchive-downloader\" target=\"_blank\">See the full comparison</a>.",
      releasesFinal: "<strong>5.16.0 is the final release of KemonoDownloader.</strong> New versions come from its successor, <a href=\"#pawchive\">Pawchive Downloader</a>.",

      // Header
      appTitle: "Kemono Downloader",
      appDescription: "A cross-platform Python app built with PyQt6 to download content from Kemono.cr, Coomer.st, and Pawchive.pw",
      githubRepo: "GitHub Repository",
  
      // Overview
      overviewTitle: "Overview",
      overviewDescription:
        'Kemono Downloader is a versatile Python-based desktop application built with PyQt6, designed to download content from <a href="https://kemono.cr" target="_blank">Kemono.cr</a>, <a href="https://coomer.st" target="_blank">Coomer.st</a>, and <a href="https://pawchive.pw" target="_blank">Pawchive.pw</a>. This tool enables users to archive individual posts or entire creator profiles from services like Patreon, Fanbox, and more, supporting a wide range of file types with customizable settings and advanced features.',
  
      // Important Notices
      importantNoticesTitle: "Important Notices",
      disclaimerTitle: "Disclaimer",
      disclaimerText1:
        "KemonoDownloader is a tool designed for personal and educational use only, to assist users in downloading content from Kemono.cr, Coomer.st, and Pawchive.pw. The maintainers of this project <strong>do not condone or support the unauthorized distribution of copyrighted material</strong>. Users are solely responsible for ensuring they have the legal right to access and download content from Kemono.cr, Coomer.st, and Pawchive.pw, and for complying with all applicable laws, as well as the terms of service of the original platforms from which the content originates (e.g., Patreon, Pixiv Fanbox, Gumroad).",
      disclaimerText2:
        "<strong>Misuse of this tool to infringe on creators' rights, violate copyright laws, or breach terms of service is strictly prohibited.</strong> The maintainers are not liable for any misuse of KemonoDownloader or any consequences arising from its use, including but not limited to legal action, financial loss, or damage to third parties.",
  
      ethicalUseTitle: "Ethical Use Guidelines",
      ethicalUseText1:
        "KemonoDownloader interacts with content from Kemono.cr, Coomer.st, and Pawchive.pw, which may include material originally posted on paywalled platforms like Patreon, Pixiv Fanbox, and Gumroad. Many creators on these platforms rely on paid subscriptions for their livelihood. Downloading and redistributing their content without permission can harm their ability to continue creating.",
      ethicalUseText2: "We strongly encourage users to:",
      ethicalUseList1: "Use KemonoDownloader responsibly and only for content you have the legal right to access.",
      ethicalUseList2:
        "Support creators directly by subscribing to their official channels on platforms like Patreon, Pixiv Fanbox, or Gumroad.",
      ethicalUseList3: "Avoid redistributing downloaded content, as this may violate copyright laws and harm creators.",
  
      risksTitle: "Risks and Limitations",
      risksLegalTitle: "Legal Risks",
      risksLegalText:
        "Downloading content from Kemono.cr may violate copyright laws or the terms of service of the original platforms. Users assume all legal risks associated with using this tool.",
      risksDependencyTitle: "Dependency on Kemono.cr, Coomer.st, and Pawchive.pw",
      risksDependencyText:
        "KemonoDownloader relies on Kemono.cr, Coomer.st, and Pawchive.pw, which have a history of inconsistent updates and downtime. If these sites become unavailable, this tool will lose its functionality.",
      risksRateLimitsTitle: "Rate Limits and Errors",
      risksRateLimitsText:
        "Kemono.cr may impose rate limits or other restrictions that affect download performance. The maintainers cannot guarantee uninterrupted access to Kemono.cr's content.",
  
      communityTitle: "Community Standards",
      communityText1:
        'We are committed to fostering a welcoming and respectful community around KemonoDownloader. Please read our <a href="https://github.com/VoxDroid/KemonoDownloader/blob/main/CODE_OF_CONDUCT.md" target="_blank">Code of Conduct</a> to understand the standards we expect from all contributors and users. Key points include:',
      communityList1: "Respecting the intellectual property rights of creators.",
      communityList2:
        "Refraining from using KemonoDownloader to engage in illegal activities, such as unauthorized distribution of copyrighted material.",
      communityList3:
        'Reporting any violations of the Code of Conduct to the maintainers via github, sourceforge or by opening a private issue labeled "Code of Conduct Violation."',
  
      // Features
      featuresTitle: "Features",
      featurePostDownloading: "Post Downloading",
      featurePostDownloadingDesc: "Easily download files from specific Kemono.cr posts using their URLs.",
      featureCreatorArchiving: "Creator Archiving",
      featureCreatorArchivingDesc: "Bulk download all posts and files from a creator's profile with a single click.",
      featureFileTypeSupport: "File Type Support",
      featureFileTypeSupportDesc: "Handle images (JPG, PNG, GIF), videos (MP4), archives (ZIP, 7Z), PDFs, and more.",
      featureConcurrentDownloads: "Concurrent Downloads",
      featureConcurrentDownloadsDesc: "Adjust the number of simultaneous downloads (1-20) for optimal performance.",
      featureFileDeduplication: "File Deduplication",
      featureFileDeduplicationDesc: "Prevent redundant downloads using URL hashes.",
      featureImagePreviews: "Image Previews",
      featureImagePreviewsDesc: "Preview images before downloading to verify content.",
      featureDetailedLogging: "Detailed Logging",
      featureDetailedLoggingDesc: "Track progress and troubleshoot issues with an in-app console.",
      featureCrossPlatformUI: "Cross-Platform UI",
      featureCrossPlatformUIDesc:
        "Built with PyQt6 for a modern, intuitive interface compatible with multiple operating systems.",
      featureMediaPlayback: "Media Playback",
      featureMediaPlaybackDesc: "Preview videos and GIFs with built-in playback controls.",
      featureMultilingualSupport: "Multilingual Support",
      featureMultilingualSupportDesc: "Switch between English, Japanese, Korean, and Simplified Chinese dynamically.",
      featureAutomaticUpdates: "Automatic Updates",
      featureAutomaticUpdatesDesc: "Check for new versions on startup with optional notifications.",
      featureCustomizableSettings: "Customizable Settings",
      featureCustomizableSettingsDesc:
        "Tailor save directories, folder names, notifications, and themes to your preference.",
      featureDownloadHistory: "Download History",
      featureDownloadHistoryDesc: "See every finished download with its files, size and status, reopen its folder, and queue it again in one click.",
      featureFavorites: "Favorites",
      featureFavoritesDesc: "Bookmark posts and creators, add notes, see when you last downloaded them, and import or export your list.",
      featureSmoothInterface: "Smooth Interface",
      featureSmoothInterfaceDesc: "Instant launch, crossfades between tabs, gliding scrolling and easing progress bars.",
      featurePreviewOnly: "Preview-Only Detection",
      featurePreviewOnlyDesc: "Files the site only keeps previews of are explained and skipped, or their previews saved, instead of failing.",
      featureDownloadReports: "Clear Download Reports",
      featureDownloadReportsDesc: "Every download ends with how many files were downloaded, only previews, missing on the server or failed.",
      featureCrashProtection: "Crash Protection",
      featureCrashProtectionDesc: "Unexpected errors show a dialog with details to report instead of closing the app.",
  
      // Installation
      installationTitle: "Installation",
      installationDescription:
        'Kemono Downloader is now packaged using <a href="https://briefcase.readthedocs.io/" target="_blank">Briefcase</a>, making it easier to run or distribute as a native application across platforms. You can either build from source or use pre-compiled binaries where available.',
      buildingWithBriefcase: "Building with Briefcase (All Platforms)",
      preCompiledBinaries: "Pre-Compiled Binaries",
  
      // Installation steps
      installStep1: "Ensure you have <strong>Python 3.9+</strong> installed on your system (Windows, macOS, Linux).",
      installStep2: "Clone this repository:<br><pre><code class=\"language-bash\">git clone https://github.com/VoxDroid/KemonoDownloader.git\ncd KemonoDownloader</code></pre>",
      installStep3: "Create and activate a virtual environment, then install the dependencies (Briefcase is included):<br><pre><code class=\"bash\">python -m venv .venv\n.venv\\Scripts\\activate        # Windows\nsource .venv/bin/activate     # macOS / Linux\npython -m pip install -r requirements.txt</code></pre>",
      installStep4: "On Linux, Qt 6.5+ also needs the <code>xcb-cursor</code> library. If the app fails to start with <code>Could not load the Qt platform plugin \"xcb\"</code>, install it:<ul><li><strong>Debian/Ubuntu/Mint</strong>: <code>sudo apt install libxcb-cursor0</code></li><li><strong>Fedora/RHEL</strong>: <code>sudo dnf install xcb-util-cursor</code></li><li><strong>Arch</strong>: <code>sudo pacman -S xcb-util-cursor</code></li><li><strong>openSUSE</strong>: <code>sudo zypper install libxcb-cursor0</code></li></ul>",
      installStep5: "Build the application:<ul><li><strong>Windows</strong>: <code>briefcase build windows</code></li><li><strong>macOS</strong>: <code>briefcase build macos</code></li><li><strong>Linux</strong>: <code>briefcase build linux</code></li></ul>",
      installStep6: "Run the application:<ul><li><strong>From source</strong> (recommended): <code>briefcase dev</code></li><li><strong>Windows</strong>: <code>briefcase run windows</code></li><li><strong>macOS</strong>: <code>briefcase run macos</code></li><li><strong>Linux</strong>: <code>briefcase run linux</code></li></ul>",
      installNote: "Note",
      installNoteText: "An internet connection is required to fetch content from Kemono.cr, Coomer.st, and Pawchive.pw.",
  
      // Pre-compiled binaries
      installWindows:
        "<strong>Windows</strong>: Download the portable <code>.exe</code> or the <code>.msi</code> installer from the <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi shop</a>. Run the msi installer or use the portable version for no-setup runs.",
      installMacOS:
        "<strong>macOS</strong>: Download the <code>.dmg</code> for Apple Silicon (arm64) or Intel (x86_64) from the <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi shop</a>. Open the DMG, drag the app to Applications, and launch it.",
      installLinux:
        "<strong>Linux</strong>: Download the <code>.deb</code> (Debian/Ubuntu), <code>.rpm</code> (Fedora/Red Hat) or <code>.pkg.tar.zst</code> (Arch) package from the <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi shop</a>. Install the package and launch the app.",
  
      // Usage
      usageTitle: "Usage",
      usageDescription:
        'Upon launching, you\'ll see an introductory screen with a "Launch" button. Click it to enter the main interface, featuring four tabs: <strong>Post Downloader</strong>, <strong>Creator Downloader</strong>, <strong>Settings</strong>, and <strong>Help</strong>. The in-app Help tab contains a comprehensive user manual.',
      gettingStarted: "Getting Started",
      postDownloaderTab: "Post Downloader Tab",
      creatorDownloaderTab: "Creator Downloader Tab",
      settingsTab: "Settings Tab",
      helpTab: "Help Tab",
  
      // Screenshots
      screenshotsTitle: "Screenshots",
      postDownloaderTabCaption: "Post Downloader Tab",
      creatorDownloaderTabCaption: "Creator Downloader Tab",
      settingsTabCaption: "Settings Tab",
  
      // Releases
      releasesTitle: "Releases",
      downloadLatestRelease: "Download Latest Release",
  
      // Support & Contributing
      supportTitle: "Support",
      contributingTitle: "Contributing",
  
      // License & Dependencies
      licenseTitle: "License",
      dependenciesTitle: "Dependencies",
  
      // SourceForge
      downloadFromSourceForge: "Download from SourceForge",
  
      // Footer
      developedBy: "Developed by",
      supportOnKofi: "Support on Ko-fi",
  
      // Language Selector
      languageSelector: "Language",
  
      // Usage steps
      usageStep1:
        "The application creates default directories (<code>Downloads</code>, <code>Cache</code>, <code>Other Files</code>) in the specified save location.",
      usageStep2: "Ensure an active internet connection to access Kemono.cr, Coomer.st, and Pawchive.pw content.",
      usageStep3: "Explore the Help tab for detailed instructions and troubleshooting tips.",
      postDownloaderStep1:
        "Enter a post URL (e.g., <code>https://kemono.cr/patreon/user/123456789/post/123456789</code> or <code>https://coomer.st/onlyfans/user/123456789/post/123456789</code>) in the \"Enter post URL\" field.",
      postDownloaderStep2: 'Click "Add to Queue" to add it to the list.',
      postDownloaderStep3:
        "Click the eye icon to view files, filter by type (e.g., JPG, ZIP), and select files to download.",
      postDownloaderStep4: 'Click "Download" to start, and monitor progress with the progress bars and console.',
      creatorDownloaderStep1:
        "Enter a creator URL (e.g., <code>https://kemono.cr/patreon/user/123456789</code> or <code>https://coomer.st/onlyfans/user/123456789</code>) in the \"Enter creator URL\" field.",
      creatorDownloaderStep2: 'Click "Add to Queue" to add it to the list.',
      creatorDownloaderStep3:
        "Click the eye icon to fetch posts, configure options (Main File, Attachments, Content Images), and select posts.",
      creatorDownloaderStep4: 'Click "Download" to begin, and track progress via the interface.',
      settingsStep1: "Set the folder name and save directory for downloads.",
      settingsStep2: "Adjust simultaneous downloads (1-20) using the slider or spinbox.",
      settingsStep3: 'Click "Apply Changes" to save.',
      helpTabDesc: "Navigate to the Help tab to read detailed guides, examples, and support information.",
  
      // Releases
      releasesWindows: "<strong>Windows</strong>: Portable <code>.exe</code> and <code>.msi</code> installer builds are available on <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>.",
      releasesMacOS: "<strong>macOS</strong>: <code>.dmg</code> builds for Apple Silicon and Intel are available on <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>.",
      releasesLinux:
        "<strong>Linux</strong>: <code>.deb</code> (Debian/Ubuntu), <code>.rpm</code> (Fedora/Red Hat) and <code>.pkg.tar.zst</code> (Arch) packages are available on <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>.",
      releasesDesc:
        "The <a href=\"https://github.com/VoxDroid/KemonoDownloader/releases\" target=\"_blank\">GitHub Releases page</a> has the release notes and source code for every version. Building from source with Briefcase is free and works on all platforms.",
  
      // Support
      supportDesc:
        "For ways to get help, report issues, or support the project's development, please see the <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/SUPPORT.md\" target=\"_blank\">Support page</a>.",
      supportInApp: "<strong>In-App Help</strong>: The Help tab contains a comprehensive user manual.",
      supportGitHub: "<strong>GitHub Discussions</strong>: Engage with the community on the <a href=\"https://github.com/VoxDroid/KemonoDownloader/discussions\" target=\"_blank\">Discussions tab</a>.",
      supportBugs: "<strong>Report Bugs</strong>: Open an issue on the <a href=\"https://github.com/VoxDroid/KemonoDownloader/issues\" target=\"_blank\">Issues page</a>.",
      supportDevelopment: "<strong>Support Development</strong>: <a href=\"https://ko-fi.com/izeno\" target=\"_blank\">Buy me a coffee on Ko-fi</a>.",
  
      // Contributing
      contributingDesc:
        "Kemono Downloader is open-source, and contributions are encouraged! Please read our <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/CONTRIBUTING.md\" target=\"_blank\">Contributing Guidelines</a> for details on how to get involved, submit pull requests, and suggest features. All contributors are expected to adhere to our <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/CODE_OF_CONDUCT.md\" target=\"_blank\">Code of Conduct</a>.",
      contributingStep1: "Fork the repository on <a href=\"https://github.com/VoxDroid/KemonoDownloader\" target=\"_blank\">GitHub</a>.",
      contributingStep2: "Create a branch for your feature or fix.",
      contributingStep3: "Submit a pull request with a clear description of your changes.",
      contributingStep4: "Adhere to coding standards and test your changes thoroughly.",
  
      // License & Dependencies
      licenseDesc:
        "This project is licensed under the <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/LICENSE\" target=\"_blank\">MIT License</a>. Use, modify, and distribute it freely per the license terms.",
      dependenciesDesc: "To build from source, install the following Python packages:",
      dependencyPyQt6: "<code>PyQt6</code> (for the GUI)",
      dependencyRequests: "<code>requests</code> (for HTTP requests)",
      dependencyBS4: "<code>beautifulsoup4</code> (for HTML parsing)",
      dependencyQtAwesome: "<code>qtawesome</code> (for icons)",
      dependencyBriefcase: "<code>briefcase</code> (for packaging the app)",
      dependencyPySocks: "<code>PySocks</code> (for SOCKS and Tor proxies)",
      dependencyFakeUserAgent: "<code>fake-useragent</code> (for browser user agents)",
      dependencyPackaging: "<code>packaging</code> (for update checks)",
      dependenciesNote:
        "All of these are listed in <code>requirements.txt</code>; install them with <code>python -m pip install -r requirements.txt</code>.",
  
      // Contributors
      contributorsTitle: "Contributors",
      contributorsDesc: "We're incredibly grateful to our amazing contributors who have helped shape Kemono Downloader into what it is today.",
      viewAllContributors: "View All Contributors",
      starHistoryTitle: "Star History",

      english: "English",
      japanese: "Japanese",
      korean: "Korean",
      chinese: "Chinese (Simplified)",
    },
    ja: {
      // Legacy notice and Pawchive Downloader
      legacyBadge: "レガシー",
      legacyBanner: "KemonoDownloader 5.16.0 が最後のリリースです。後継の <strong>Pawchive Downloader</strong> をご覧ください",
      pawchiveKicker: "後継アプリ",
      pawchiveTitle: "Pawchive Downloader のご紹介",
      pawchiveLead: "KemonoDownloader はレガシープロジェクトになり、5.16.0 が最後のリリースです。Pawchive Downloader は Windows、macOS、Linux、Android 向けのネイティブアプリとして一から作り直され、Pawchive、Kemono、Coomer からのダウンロードに加え、さらに多くの機能を備えています。",
      pawchivePoint1: "<i class=\"fas fa-feather\"></i> サイズは 54〜82 MB から約 6 MB に",
      pawchivePoint2: "<i class=\"fas fa-link\"></i> 投稿で共有された Mega、Google Drive、Dropbox、Pixeldrain、GoFile、MediaFire のリンクもダウンロード",
      pawchivePoint3: "<i class=\"fas fa-redo\"></i> 中断したダウンロードを再開し、すべてのファイルの SHA-256 を確認",
      pawchivePoint4: "<i class=\"fas fa-server\"></i> メディアサーバーの停止を検知し、サムネイルの保存や後での再試行を提案",
      pawchivePoint5: "<i class=\"fas fa-bell\"></i> クリエイター検索、通知付きウォッチリスト、トレイ常駐、9 言語に対応",
      pawchivePoint6: "<i class=\"fas fa-images\"></i> ダウンロードしたすべてをオフラインで見られるライブラリと、ダウンロードをアプリに渡すブラウザ拡張機能",
      pawchiveGithub: "GitHub で Pawchive Downloader を見る",
      pawchiveNote: "KemonoDownloader は引き続き公開され、オープンソースのままですが、新機能やサイト対応の更新は Pawchive Downloader で行われます。<a href=\"https://github.com/VoxDroid/KemonoDownloader#moving-to-pawchive-downloader\" target=\"_blank\">詳しい比較を見る</a>。",
      releasesFinal: "<strong>5.16.0 が KemonoDownloader の最後のリリースです。</strong>新しいバージョンは後継の <a href=\"#pawchive\">Pawchive Downloader</a> で提供されます。",

      // Header
      appTitle: "ケモノダウンローダー",
      appDescription:
        "Kemono.cr、Coomer.st、Pawchive.pwからコンテンツをダウンロードするためのPyQt6で構築されたクロスプラットフォームPythonアプリ",
      githubRepo: "GitHubリポジトリ",
  
      // Overview
      overviewTitle: "概要",
      overviewDescription:
        'ケモノダウンローダーは、<a href="https://kemono.cr" target="_blank">Kemono.cr</a>、<a href="https://coomer.st" target="_blank">Coomer.st</a>、<a href="https://pawchive.pw" target="_blank">Pawchive.pw</a>からコンテンツをダウンロードするために設計された、PyQt6で構築された多目的なPythonベースのデスクトップアプリケーションです。このツールを使用すると、ユーザーはPatreon、Fanboxなどのサービスから個々の投稿やクリエイターのプロフィール全体をアーカイブできます。カスタマイズ可能な設定と高度な機能を備えた幅広いファイルタイプをサポートしています。',
  
      // Important Notices
      importantNoticesTitle: "重要なお知らせ",
      disclaimerTitle: "免責事項",
      disclaimerText1:
        "ケモノダウンローダーは、Kemono.cr、Coomer.st、Pawchive.pwからコンテンツをダウンロードするユーザーを支援するための個人的および教育的使用のみを目的としたツールです。このプロジェクトのメンテナーは、<strong>著作権で保護されたマテリアルの不正な配布を容認または支持しません</strong>。ユーザーは、Kemono.cr、Coomer.st、Pawchive.pwからコンテンツにアクセスおよびダウンロードする法的権利を確保し、適用されるすべての法律、およびコンテンツの元のプラットフォーム（Patreon、Pixiv Fanbox、Gumroadなど）のサービス利用規約を遵守する責任があります。",
      disclaimerText2:
        "<strong>このツールを使用してクリエイターの権利を侵害したり、著作権法に違反したり、サービス利用規約に違反したりすることは固く禁じられています。</strong>メンテナーは、ケモノダウンローダーの誤用や、法的措置、経済的損失、第三者への損害を含むがこれらに限定されない、その使用から生じる結果について責任を負いません。",
  
      ethicalUseTitle: "倫理的使用ガイドライン",
      ethicalUseText1:
        "ケモノダウンローダーは、Kemono.cr、Coomer.st、Pawchive.pwのコンテンツと対話します。これには、PatreonやPixiv Fanbox、Gumroadなどの有料プラットフォームに元々投稿されたマテリアルが含まれる場合があります。これらのプラットフォームの多くのクリエイターは、生計を立てるために有料サブスクリプションに依存しています。許可なくコンテンツをダウンロードして再配布すると、クリエイターが創作を続ける能力を損なう可能性があります。",
      ethicalUseText2: "ユーザーに強く推奨します：",
      ethicalUseList1:
        "ケモノダウンローダーを責任を持って使用し、アクセスする法的権利があるコンテンツにのみ使用してください。",
      ethicalUseList2:
        "Patreon、Pixiv Fanbox、Gumroadなどのプラットフォームで公式チャンネルに登録して、クリエイターを直接サポートしてください。",
      ethicalUseList3:
        "ダウンロードしたコンテンツの再配布を避けてください。著作権法に違反し、クリエイターに害を与える可能性があります。",
  
      risksTitle: "リスクと制限",
      risksLegalTitle: "法的リスク",
      risksLegalText:
        "Kemono.crからコンテンツをダウンロードすると、著作権法や元のプラットフォームのサービス利用規約に違反する可能性があります。ユーザーはこのツールを使用することに関連するすべての法的リスクを負います。",
      risksDependencyTitle: "Kemono.cr、Coomer.st、Pawchive.pwへの依存",
      risksDependencyText:
        "ケモノダウンローダーはKemono.cr、Coomer.st、Pawchive.pwに依存しており、これらのサイトは一貫性のない更新とダウンタイムの履歴があります。これらのサイトが利用できなくなった場合、このツールは機能を失います。",
      risksRateLimitsTitle: "レート制限とエラー",
      risksRateLimitsText:
        "Kemono.crはダウンロードパフォーマンスに影響を与えるレート制限やその他の制限を課す場合があります。メンテナーはKemono.crのコンテンツへの中断のないアクセスを保証できません。",
  
      communityTitle: "コミュニティ基準",
      communityText1:
        '私たちはケモノダウンローダーを中心に、歓迎的で敬意を持ったコミュニティを育成することに取り組んでいます。すべての貢献者とユーザーに期待する基準を理解するために、<a href="https://github.com/VoxDroid/KemonoDownloader/blob/main/CODE_OF_CONDUCT.md" target="_blank">行動規範</a>をお読みください。主なポイントは次のとおりです：',
      communityList1: "クリエイターの知的財産権を尊重すること。",
      communityList2:
        "ケモノダウンローダーを使用して、著作権で保護されたマテリアルの不正な配布などの違法行為に従事することを控えること。",
      communityList3:
        "行動規範の違反をgithub、sourceforgeを通じて、または「行動規範違反」というラベルの付いたプライベートな問題を開くことでメンテナーに報告すること。",
  
      // Features
      featuresTitle: "機能",
      featurePostDownloading: "投稿ダウンロード",
      featurePostDownloadingDesc: "URLを使用して特定のKemono.cr投稿からファイルを簡単にダウンロードできます。",
      featureCreatorArchiving: "クリエイターアーカイブ",
      featureCreatorArchivingDesc: "クリエイターのプロフィールからすべての投稿とファイルを一度にダウンロードできます。",
      featureFileTypeSupport: "ファイルタイプサポート",
      featureFileTypeSupportDesc: "画像（JPG、PNG、GIF）、動画（MP4）、アーカイブ（ZIP、7Z）、PDFなどを処理します。",
      featureConcurrentDownloads: "同時ダウンロード",
      featureConcurrentDownloadsDesc: "最適なパフォーマンスのために同時ダウンロード数（1〜20）を調整します。",
      featureFileDeduplication: "ファイル重複排除",
      featureFileDeduplicationDesc: "URLハッシュを使用して冗長なダウンロードを防止します。",
      featureImagePreviews: "画像プレビュー",
      featureImagePreviewsDesc: "ダウンロード前に画像をプレビューしてコンテンツを確認します。",
      featureDetailedLogging: "詳細なログ記録",
      featureDetailedLoggingDesc: "アプリ内コンソールで進捗状況を追跡し、問題をトラブルシューティングします。",
      featureCrossPlatformUI: "クロスプラットフォームUI",
      featureCrossPlatformUIDesc:
        "PyQt6で構築された、複数のオペレーティングシステムと互換性のあるモダンで直感的なインターフェース。",
      featureMediaPlayback: "メディア再生",
      featureMediaPlaybackDesc: "内蔵の再生コントロールで動画やGIFをプレビューします。",
      featureMultilingualSupport: "多言語サポート",
      featureMultilingualSupportDesc: "英語、日本語、韓国語、簡体字中国語を動的に切り替えます。",
      featureAutomaticUpdates: "自動更新",
      featureAutomaticUpdatesDesc: "起動時に新しいバージョンをチェックし、オプションの通知を提供します。",
      featureCustomizableSettings: "カスタマイズ可能な設定",
      featureCustomizableSettingsDesc: "保存ディレクトリ、フォルダ名、通知、テーマを好みに合わせて調整します。",
      featureDownloadHistory: "ダウンロード履歴",
      featureDownloadHistoryDesc: "完了したダウンロードをファイル数・サイズ・状態とともに表示し、フォルダーを開いたりワンクリックでキューに戻したりできます。",
      featureFavorites: "お気に入り",
      featureFavoritesDesc: "投稿やクリエイターをブックマークし、メモを付け、最後にダウンロードした日時を確認し、リストをインポート・エクスポートできます。",
      featureSmoothInterface: "スムーズなインターフェース",
      featureSmoothInterfaceDesc: "即座に起動、タブ間のクロスフェード、滑らかなスクロールとプログレスバー。",
      featurePreviewOnly: "プレビューのみの検出",
      featurePreviewOnlyDesc: "プレビューしか残っていないファイルは、失敗する代わりに理由を説明してスキップ、またはプレビューを保存します。",
      featureDownloadReports: "わかりやすい結果",
      featureDownloadReportsDesc: "各ダウンロードの最後に、ダウンロード済み・プレビューのみ・サーバー上になし・失敗の件数を表示します。",
      featureCrashProtection: "クラッシュ防止",
      featureCrashProtectionDesc: "予期しないエラーが起きてもアプリを終了せず、報告用の詳細を表示します。",
  
      // Installation
      installationTitle: "インストール",
      installationDescription:
        'ケモノダウンローダーは現在、<a href="https://briefcase.readthedocs.io/" target="_blank">Briefcase</a>を使用してパッケージ化されており、プラットフォーム間でネイティブアプリケーションとして実行または配布することが容易になっています。ソースからビルドするか、利用可能な場合は事前コンパイルされたバイナリを使用できます。',
      buildingWithBriefcase: "Briefcaseでのビルド（すべてのプラットフォーム）",
      preCompiledBinaries: "事前コンパイルされたバイナリ",
  
      // Installation steps
      installStep1:
        "<strong>Python 3.9+</strong>がシステム（Windows、macOS、Linux）にインストールされていることを確認してください。",
      installStep2: "このリポジトリをクローンします：<br><pre><code class=\"language-bash\">git clone https://github.com/VoxDroid/KemonoDownloader.git\ncd KemonoDownloader</code></pre>",
      installStep3: "仮想環境を作成して有効化し、依存関係をインストールします（Briefcaseも含まれます）：<br><pre><code class=\"bash\">python -m venv .venv\n.venv\\Scripts\\activate        # Windows\nsource .venv/bin/activate     # macOS / Linux\npython -m pip install -r requirements.txt</code></pre>",
      installStep4: "Linuxでは、Qt 6.5以降に<code>xcb-cursor</code>ライブラリも必要です。起動時に<code>Could not load the Qt platform plugin \"xcb\"</code>と表示される場合は、インストールしてください：<ul><li><strong>Debian/Ubuntu/Mint</strong>：<code>sudo apt install libxcb-cursor0</code></li><li><strong>Fedora/RHEL</strong>：<code>sudo dnf install xcb-util-cursor</code></li><li><strong>Arch</strong>：<code>sudo pacman -S xcb-util-cursor</code></li><li><strong>openSUSE</strong>：<code>sudo zypper install libxcb-cursor0</code></li></ul>",
      installStep5: "アプリケーションをビルドします：<ul><li><strong>Windows</strong>：<code>briefcase build windows</code></li><li><strong>macOS</strong>：<code>briefcase build macos</code></li><li><strong>Linux</strong>：<code>briefcase build linux</code></li></ul>",
      installStep6: "アプリケーションを実行します：<ul><li><strong>ソースから直接</strong>（推奨）：<code>briefcase dev</code></li><li><strong>Windows</strong>：<code>briefcase run windows</code></li><li><strong>macOS</strong>：<code>briefcase run macos</code></li><li><strong>Linux</strong>：<code>briefcase run linux</code></li></ul>",
      installNote: "注意",
      installNoteText: "Kemono.cr、Coomer.st、Pawchive.pwからコンテンツを取得するにはインターネット接続が必要です。",
  
      // Pre-compiled binaries
      installWindows:
        "<strong>Windows</strong>：<a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fiショップ</a>からポータブル版<code>.exe</code>または<code>.msi</code>インストーラーをダウンロードします。msiインストーラーを実行するか、セットアップ不要のポータブル版を使用します。",
      installMacOS:
        "<strong>macOS</strong>：<a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fiショップ</a>からApple Silicon（arm64）用またはIntel（x86_64）用の<code>.dmg</code>をダウンロードします。DMGを開き、アプリをApplicationsにドラッグして起動します。",
      installLinux:
        "<strong>Linux</strong>：<a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fiショップ</a>から<code>.deb</code>（Debian/Ubuntu用）、<code>.rpm</code>（Fedora/Red Hat用）、または<code>.pkg.tar.zst</code>（Arch用）パッケージをダウンロードします。パッケージをインストールしてアプリを起動します。",
  
      // Usage
      usageTitle: "使用方法",
      usageDescription:
        "起動すると、「起動」ボタンのある紹介画面が表示されます。クリックすると、<strong>投稿ダウンローダー</strong>、<strong>クリエイターダウンローダー</strong>、<strong>設定</strong>、<strong>ヘルプ</strong>の4つのタブを備えたメインインターフェースに入ります。アプリ内のヘルプタブには包括的なユーザーマニュアルが含まれています。",
      gettingStarted: "はじめに",
      postDownloaderTab: "投稿ダウンローダータブ",
      creatorDownloaderTab: "クリエイターダウンローダータブ",
      settingsTab: "設定タブ",
      helpTab: "ヘルプタブ",
  
      // Screenshots
      screenshotsTitle: "スクリーンショット",
      postDownloaderTabCaption: "投稿ダウンローダータブ",
      creatorDownloaderTabCaption: "クリエイターダウンローダータブ",
      settingsTabCaption: "設定タブ",
  
      // Releases
      releasesTitle: "リリース",
      downloadLatestRelease: "最新リリースをダウンロード",
  
      // Support & Contributing
      supportTitle: "サポート",
      contributingTitle: "貢献",
  
      // License & Dependencies
      licenseTitle: "ライセンス",
      dependenciesTitle: "依存関係",
  
      // SourceForge
      downloadFromSourceForge: "SourceForgeからダウンロード",
  
      // Footer
      developedBy: "開発者：",
      supportOnKofi: "Ko-fiでサポート",
  
      // Language Selector
      languageSelector: "言語",
  
      // Usage steps
      usageStep1:
        "アプリケーションは指定された保存場所にデフォルトのディレクトリ（<code>Downloads</code>、<code>Cache</code>、<code>Other Files</code>）を作成します。",
      usageStep2: "Kemono.cr、Coomer.st、Pawchive.pwのコンテンツにアクセスするには、アクティブなインターネット接続が必要です。",
      usageStep3: "詳細な説明やトラブルシューティングのヒントについては、ヘルプタブを参照してください。",
      postDownloaderStep1:
        "「投稿URLを入力」フィールドに投稿URL（例：<code>https://kemono.cr/patreon/user/123456789/post/123456789</code>または<code>https://coomer.st/onlyfans/user/123456789/post/123456789</code>）を入力します。",
      postDownloaderStep2: "「キューに追加」をクリックしてリストに追加します。",
      postDownloaderStep3:
        "目のアイコンをクリックしてファイルを表示し、タイプ（JPG、ZIPなど）でフィルタリングし、ダウンロードするファイルを選択します。",
      postDownloaderStep4: "「ダウンロード」をクリックして開始し、プログレスバーとコンソールで進行状況を監視します。",
      creatorDownloaderStep1:
        "「クリエイターURLを入力」フィールドにクリエイターURL（例：<code>https://kemono.cr/patreon/user/123456789</code>または<code>https://coomer.st/onlyfans/user/123456789</code>）を入力します。",
      creatorDownloaderStep2: "「キューに追加」をクリックしてリストに追加します。",
      creatorDownloaderStep3:
        "目のアイコンをクリックして投稿を取得し、オプション（メインファイル、添付ファイル、コンテンツ画像）を設定し、投稿を選択します。",
      creatorDownloaderStep4: "「ダウンロード」をクリックして開始し、インターフェースで進行状況を追跡します。",
      settingsStep1: "ダウンロードのフォルダ名と保存ディレクトリを設定します。",
      settingsStep2: "スライダーまたはスピンボックスを使用して同時ダウンロード数（1〜20）を調整します。",
      settingsStep3: "「変更を適用」をクリックして保存します。",
      helpTabDesc: "ヘルプタブに移動して、詳細なガイド、例、およびサポート情報を読みます。",
  
      // Releases
      releasesWindows: "<strong>Windows</strong>：ポータブル版<code>.exe</code>と<code>.msi</code>インストーラーは<a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>で入手できます。",
      releasesMacOS:
        "<strong>macOS</strong>：Apple Silicon用およびIntel用の<code>.dmg</code>は<a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>で入手できます。",
      releasesLinux:
        "<strong>Linux</strong>：<code>.deb</code>（Debian/Ubuntu用）、<code>.rpm</code>（Fedora/Red Hat用）、<code>.pkg.tar.zst</code>（Arch用）パッケージは<a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>で入手できます。",
      releasesDesc:
        "<a href=\"https://github.com/VoxDroid/KemonoDownloader/releases\" target=\"_blank\">GitHubのリリースページ</a>には、各バージョンのリリースノートとソースコードがあります。Briefcaseを使ったソースからのビルドは無料で、すべてのプラットフォームで利用できます。",
  
      // Support
      supportDesc:
        "ヘルプの入手方法、問題の報告、またはプロジェクトの開発をサポートする方法については、<a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/SUPPORT.md\" target=\"_blank\">サポートページ</a>を参照してください。",
      supportInApp: "<strong>アプリ内ヘルプ</strong>：ヘルプタブには包括的なユーザーマニュアルが含まれています。",
      supportGitHub: "<strong>GitHub Discussions</strong>：<a href=\"https://github.com/VoxDroid/KemonoDownloader/discussions\" target=\"_blank\">ディスカッションタブ</a>でコミュニティと交流します。",
      supportBugs: "<strong>バグの報告</strong>：<a href=\"https://github.com/VoxDroid/KemonoDownloader/issues\" target=\"_blank\">問題ページ</a>で問題を開きます。",
      supportDevelopment: "<strong>開発のサポート</strong>：<a href=\"https://ko-fi.com/izeno\" target=\"_blank\">Ko-fiでコーヒーを買ってください</a>。",
  
      // Contributing
      contributingDesc:
        "ケモノダウンローダーはオープンソースであり、貢献を奨励しています！参加方法、プルリクエストの提出方法、機能の提案方法の詳細については、<a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/CONTRIBUTING.md\" target=\"_blank\">貢献ガイドライン</a>をお読みください。すべての貢献者は<a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/CODE_OF_CONDUCT.md\" target=\"_blank\">行動規範</a>に従うことが期待されています。",
      contributingStep1: "<a href=\"https://github.com/VoxDroid/KemonoDownloader\" target=\"_blank\">GitHub</a>でリポジトリをフォークします。",
      contributingStep2: "機能または修正のためのブランチを作成します。",
      contributingStep3: "変更の明確な説明を含むプルリクエストを提出します。",
      contributingStep4: "コーディング標準に従い、変更を徹底的にテストします。",
  
      // License & Dependencies
      licenseDesc:
        "このプロジェクトは<a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/LICENSE\" target=\"_blank\">MITライセンス</a>の下でライセンスされています。ライセンス条項に従って自由に使用、変更、配布してください。",
      dependenciesDesc: "ソースからビルドするには、次のPythonパッケージをインストールしてください：",
      dependencyPyQt6: "<code>PyQt6</code>（GUIのため）",
      dependencyRequests: "<code>requests</code>（HTTPリクエストのため）",
      dependencyBS4: "<code>beautifulsoup4</code>（HTML解析のため）",
      dependencyQtAwesome: "<code>qtawesome</code>（アイコンのため）",
      dependencyBriefcase: "<code>briefcase</code>（アプリのパッケージングのため）",
      dependencyPySocks: "<code>PySocks</code>（SOCKSおよびTorプロキシのため）",
      dependencyFakeUserAgent: "<code>fake-useragent</code>（ブラウザーのユーザーエージェントのため）",
      dependencyPackaging: "<code>packaging</code>（更新の確認のため）",
      dependenciesNote:
        "これらはすべて<code>requirements.txt</code>に記載されています。<code>python -m pip install -r requirements.txt</code>でインストールしてください。",

      // Contributors
      contributorsTitle: "貢献者",
      contributorsDesc: "Kemono Downloader を今日の姿に形作ってくれた素晴らしい貢献者に心から感謝します。",
      viewAllContributors: "すべての貢献者を表示",
      starHistoryTitle: "スター履歴",

      english: "英語",
      japanese: "日本語",
      korean: "韓国語",
      chinese: "中国語（簡体字）",
    },
    ko: {
      // Legacy notice and Pawchive Downloader
      legacyBadge: "레거시",
      legacyBanner: "KemonoDownloader 5.16.0이 마지막 릴리스입니다. 후속작 <strong>Pawchive Downloader</strong>를 만나보세요",
      pawchiveKicker: "후속 프로젝트",
      pawchiveTitle: "Pawchive Downloader를 소개합니다",
      pawchiveLead: "KemonoDownloader는 이제 레거시 프로젝트이며 5.16.0이 마지막 릴리스입니다. Pawchive Downloader는 Windows, macOS, Linux, Android용 네이티브 앱으로 처음부터 다시 만들어졌고, Pawchive, Kemono, Coomer에서 다운로드할 수 있으며 훨씬 더 많은 기능을 갖추고 있습니다.",
      pawchivePoint1: "<i class=\"fas fa-feather\"></i> 크기가 54~82MB에서 약 6MB로",
      pawchivePoint2: "<i class=\"fas fa-link\"></i> 게시물에 공유된 Mega, Google Drive, Dropbox, Pixeldrain, GoFile, MediaFire 링크도 다운로드",
      pawchivePoint3: "<i class=\"fas fa-redo\"></i> 중단된 다운로드를 이어 받고 모든 파일의 SHA-256을 확인",
      pawchivePoint4: "<i class=\"fas fa-server\"></i> 미디어 서버 장애를 감지하고 썸네일 저장이나 나중에 다시 시도를 제안",
      pawchivePoint5: "<i class=\"fas fa-bell\"></i> 크리에이터 검색, 알림이 있는 관심 목록, 트레이, 9개 언어",
      pawchivePoint6: "<i class=\"fas fa-images\"></i> 다운로드한 모든 것을 오프라인으로 보는 라이브러리, 다운로드를 앱에 넘기는 브라우저 확장 프로그램",
      pawchiveGithub: "GitHub에서 Pawchive Downloader 보기",
      pawchiveNote: "KemonoDownloader는 계속 공개되고 오픈 소스로 유지되지만, 새 기능과 사이트 업데이트는 이제 Pawchive Downloader에 추가됩니다. <a href=\"https://github.com/VoxDroid/KemonoDownloader#moving-to-pawchive-downloader\" target=\"_blank\">전체 비교 보기</a>.",
      releasesFinal: "<strong>5.16.0이 KemonoDownloader의 마지막 릴리스입니다.</strong> 새 버전은 후속작인 <a href=\"#pawchive\">Pawchive Downloader</a>에서 제공됩니다.",

      // Header
      appTitle: "케모노 다운로더",
      appDescription: "Kemono.cr, Coomer.st, Pawchive.pw에서 콘텐츠를 다운로드하기 위해 PyQt6로 구축된 크로스 플랫폼 Python 앱",
      githubRepo: "GitHub 저장소",
  
      // Overview
      overviewTitle: "개요",
      overviewDescription:
        '케모노 다운로더는 <a href="https://kemono.cr" target="_blank">Kemono.cr</a>, <a href="https://coomer.st" target="_blank">Coomer.st</a>, <a href="https://pawchive.pw" target="_blank">Pawchive.pw</a>에서 콘텐츠를 다운로드하도록 설계된 PyQt6로 구축된 다목적 Python 기반 데스크톱 애플리케이션입니다. 이 도구를 사용하면 사용자가 Patreon, Fanbox 등과 같은 서비스에서 개별 게시물이나 전체 크리에이터 프로필을 보관할 수 있으며, 사용자 정의 가능한 설정과 고급 기능으로 다양한 파일 유형을 지원합니다.',
  
      // Important Notices
      importantNoticesTitle: "중요 공지사항",
      disclaimerTitle: "면책 조항",
      disclaimerText1:
        "케모노 다운로더는 Kemono.cr, Coomer.st, Pawchive.pw에서 콘텐츠를 다운로드하는 사용자를 지원하기 위한 개인 및 교육용으로만 설계된 도구입니다. 이 프로젝트의 관리자는 <strong>저작권이 있는 자료의 무단 배포를 용인하거나 지원하지 않습니다</strong>. 사용자는 Kemono.cr, Coomer.st, Pawchive.pw에서 콘텐츠에 접근하고 다운로드할 법적 권리를 확보하고, 모든 관련 법률 및 콘텐츠가 발생한 원본 플랫폼(예: Patreon, Pixiv Fanbox, Gumroad)의 서비스 약관을 준수할 책임이 있습니다.",
      disclaimerText2:
        "<strong>이 도구를 크리에이터의 권리를 침해하거나, 저작권법을 위반하거나, 서비스 약관을 위반하는 데 오용하는 것은 엄격히 금지됩니다.</strong> 관리자는 케모노 다운로더의 오용이나 법적 조치, 재정적 손실, 제3자에 대한 손해를 포함하되 이에 국한되지 않는 사용으로 인한 결과에 대해 책임을 지지 않습니다.",
  
      ethicalUseTitle: "윤리적 사용 지침",
      ethicalUseText1:
        "케모노 다운로더는 Kemono.cr, Coomer.st, Pawchive.pw의 콘텐츠와 상호 작용하며, 여기에는 Patreon, Pixiv Fanbox, Gumroad와 같은 유료 플랫폼에 원래 게시된 자료가 포함될 수 있습니다. 이러한 플랫폼의 많은 크리에이터들은 생계를 위해 유료 구독에 의존합니다. 허가 없이 콘텐츠를 다운로드하고 재배포하면 크리에이터가 계속 창작할 수 있는 능력을 해칠 수 있습니다.",
      ethicalUseText2: "사용자에게 강력히 권장합니다:",
      ethicalUseList1: "케모노 다운로더를 책임감 있게 사용하고 접근할 법적 권리가 있는 콘텐츠에만 사용하세요.",
      ethicalUseList2:
        "Patreon, Pixiv Fanbox, Gumroad와 같은 플랫폼에서 공식 채널을 구독하여 크리에이터를 직접 지원하세요.",
      ethicalUseList3: "다운로드한 콘텐츠를 재배포하지 마세요. 저작권법을 위반하고 크리에이터에게 해를 끼칠 수 있습니다.",
  
      risksTitle: "위험 및 제한 사항",
      risksLegalTitle: "법적 위험",
      risksLegalText:
        "Kemono.cr에서 콘텐츠를 다운로드하면 저작권법이나 원본 플랫폼의 서비스 약관을 위반할 수 있습니다. 사용자는 이 도구 사용과 관련된 모든 법적 위험을 감수합니다.",
      risksDependencyTitle: "Kemono.cr, Coomer.st, Pawchive.pw에 대한 의존성",
      risksDependencyText:
        "케모노 다운로더는 Kemono.cr, Coomer.st, Pawchive.pw에 의존하며, 이러한 사이트는 일관성 없는 업데이트와 다운타임 이력이 있습니다. 이러한 사이트를 사용할 수 없게 되면 이 도구는 기능을 잃게 됩니다.",
      risksRateLimitsTitle: "속도 제한 및 오류",
      risksRateLimitsText:
        "Kemono.cr는 다운로드 성능에 영향을 미치는 속도 제한이나 기타 제한을 부과할 수 있습니다. 관리자는 Kemono.cr 콘텐츠에 대한 중단 없는 접근을 보장할 수 없습니다.",
  
      communityTitle: "커뮤니티 표준",
      communityText1:
        '우리는 케모노 다운로더를 중심으로 환영하고 존중하는 커뮤니티를 조성하기 위해 노력하고 있습니다. 모든 기여자와 사용자에게 기대하는 표준을 이해하기 위해 <a href="https://github.com/VoxDroid/KemonoDownloader/blob/main/CODE_OF_CONDUCT.md" target="_blank">행동 강령</a>을 읽어보세요. 주요 내용은 다음과 같습니다:',
      communityList1: "크리에이터의 지적 재산권을 존중하세요.",
      communityList2: "케모노 다운로더를 사용하여 저작권이 있는 자료의 무단 배포와 같은 불법 활동에 참여하지 마세요.",
      communityList3:
        '행동 강령 위반 사항을 github, sourceforge를 통해 또는 "행동 강령 위반"이라는 라벨이 붙은 비공개 이슈를 열어 관리자에게 보고하세요.',
  
      // Features
      featuresTitle: "기능",
      featurePostDownloading: "게시물 다운로드",
      featurePostDownloadingDesc: "URL을 사용하여 특정 Kemono.cr 게시물에서 파일을 쉽게 다운로드할 수 있습니다.",
      featureCreatorArchiving: "크리에이터 아카이빙",
      featureCreatorArchivingDesc: "한 번의 클릭으로 크리에이터 프로필에서 모든 게시물과 파일을 일괄 다운로드합니다.",
      featureFileTypeSupport: "파일 유형 지원",
      featureFileTypeSupportDesc: "이미지(JPG, PNG, GIF), 비디오(MP4), 아카이브(ZIP, 7Z), PDF 등을 처리합니다.",
      featureConcurrentDownloads: "동시 다운로드",
      featureConcurrentDownloadsDesc: "최적의 성능을 위해 동시 다운로드 수(1-20)를 조정합니다.",
      featureFileDeduplication: "파일 중복 제거",
      featureFileDeduplicationDesc: "URL 해시를 사용하여 중복 다운로드를 방지합니다.",
      featureImagePreviews: "이미지 미리보기",
      featureImagePreviewsDesc: "다운로드 전에 이미지를 미리 보고 콘텐츠를 확인합니다.",
      featureDetailedLogging: "상세 로깅",
      featureDetailedLoggingDesc: "앱 내 콘솔로 진행 상황을 추적하고 문제를 해결합니다.",
      featureCrossPlatformUI: "크로스 플랫폼 UI",
      featureCrossPlatformUIDesc:
        "여러 운영 체제와 호환되는 현대적이고 직관적인 인터페이스를 위해 PyQt6로 구축되었습니다.",
      featureMediaPlayback: "미디어 재생",
      featureMediaPlaybackDesc: "내장된 재생 컨트롤로 비디오와 GIF를 미리 봅니다.",
      featureMultilingualSupport: "다국어 지원",
      featureMultilingualSupportDesc: "영어, 일본어, 한국어, 중국어 간체를 동적으로 전환합니다.",
      featureAutomaticUpdates: "자동 업데이트",
      featureAutomaticUpdatesDesc: "시작 시 새 버전을 확인하고 선택적 알림을 제공합니다.",
      featureCustomizableSettings: "사용자 정의 설정",
      featureCustomizableSettingsDesc: "저장 디렉토리, 폴더 이름, 알림 및 테마를 원하는 대로 조정합니다.",
      featureDownloadHistory: "다운로드 기록",
      featureDownloadHistoryDesc: "완료된 모든 다운로드를 파일 수, 크기, 상태와 함께 보고, 폴더를 다시 열거나 클릭 한 번으로 대기열에 다시 추가합니다.",
      featureFavorites: "즐겨찾기",
      featureFavoritesDesc: "게시물과 크리에이터를 북마크하고 메모를 추가하며, 마지막 다운로드 시각을 확인하고 목록을 가져오거나 내보냅니다.",
      featureSmoothInterface: "부드러운 인터페이스",
      featureSmoothInterfaceDesc: "즉시 실행, 탭 간 크로스페이드, 부드러운 스크롤과 진행률 표시줄.",
      featurePreviewOnly: "미리보기 전용 감지",
      featurePreviewOnlyDesc: "미리보기만 남은 파일은 실패하는 대신 이유를 설명하고 건너뛰거나 미리보기를 저장합니다.",
      featureDownloadReports: "명확한 다운로드 결과",
      featureDownloadReportsDesc: "각 다운로드가 끝나면 다운로드됨, 미리보기만, 서버에 없음, 실패 파일 수를 보여 줍니다.",
      featureCrashProtection: "충돌 방지",
      featureCrashProtectionDesc: "예기치 않은 오류가 발생해도 앱을 종료하지 않고 신고용 세부 정보를 표시합니다.",
  
      // Installation
      installationTitle: "설치",
      installationDescription:
        '케모노 다운로더는 이제 <a href="https://briefcase.readthedocs.io/" target="_blank">Briefcase</a>를 사용하여 패키징되어 플랫폼 간에 네이티브 애플리케이션으로 실행하거나 배포하기가 더 쉬워졌습니다. 소스에서 빌드하거나 사용 가능한 경우 미리 컴파일된 바이너리를 사용할 수 있습니다.',
      buildingWithBriefcase: "Briefcase로 빌드하기 (모든 플랫폼)",
      preCompiledBinaries: "미리 컴파일된 바이너리",
  
      // Installation steps
      installStep1: "시스템(Windows, macOS, Linux)에 <strong>Python 3.9+</strong>가 설치되어 있는지 확인하세요.",
      installStep2: "이 저장소를 복제합니다:<br><pre><code class=\"language-bash\">git clone https://github.com/VoxDroid/KemonoDownloader.git\ncd KemonoDownloader</code></pre>",
      installStep3: "가상 환경을 만들어 활성화한 다음 의존성을 설치합니다(Briefcase 포함):<br><pre><code class=\"bash\">python -m venv .venv\n.venv\\Scripts\\activate        # Windows\nsource .venv/bin/activate     # macOS / Linux\npython -m pip install -r requirements.txt</code></pre>",
      installStep4: "Linux에서는 Qt 6.5 이상에 <code>xcb-cursor</code> 라이브러리도 필요합니다. 실행 시 <code>Could not load the Qt platform plugin \"xcb\"</code> 오류가 나타나면 설치하세요:<ul><li><strong>Debian/Ubuntu/Mint</strong>: <code>sudo apt install libxcb-cursor0</code></li><li><strong>Fedora/RHEL</strong>: <code>sudo dnf install xcb-util-cursor</code></li><li><strong>Arch</strong>: <code>sudo pacman -S xcb-util-cursor</code></li><li><strong>openSUSE</strong>: <code>sudo zypper install libxcb-cursor0</code></li></ul>",
      installStep5: "애플리케이션을 빌드합니다:<ul><li><strong>Windows</strong>: <code>briefcase build windows</code></li><li><strong>macOS</strong>: <code>briefcase build macos</code></li><li><strong>Linux</strong>: <code>briefcase build linux</code></li></ul>",
      installStep6: "애플리케이션을 실행합니다:<ul><li><strong>소스에서 바로 실행</strong>(권장): <code>briefcase dev</code></li><li><strong>Windows</strong>: <code>briefcase run windows</code></li><li><strong>macOS</strong>: <code>briefcase run macos</code></li><li><strong>Linux</strong>: <code>briefcase run linux</code></li></ul>",
      installNote: "참고",
      installNoteText: "Kemono.cr, Coomer.st, Pawchive.pw에서 콘텐츠를 가져오려면 인터넷 연결이 필요합니다.",
  
      // Pre-compiled binaries
      installWindows:
        "<strong>Windows</strong>: <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi 상점</a>에서 포터블 <code>.exe</code> 또는 <code>.msi</code> 설치 프로그램을 다운로드하세요. msi 설치 프로그램을 실행하거나 설치가 필요 없는 포터블 버전을 사용하세요.",
      installMacOS:
        "<strong>macOS</strong>: <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi 상점</a>에서 Apple Silicon(arm64)용 또는 Intel(x86_64)용 <code>.dmg</code>를 다운로드하세요. DMG를 열고 앱을 Applications로 드래그한 다음 실행하세요.",
      installLinux:
        "<strong>Linux</strong>: <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi 상점</a>에서 <code>.deb</code>(Debian/Ubuntu용), <code>.rpm</code>(Fedora/Red Hat용) 또는 <code>.pkg.tar.zst</code>(Arch용) 패키지를 다운로드하세요. 패키지를 설치하고 앱을 실행하세요.",
  
      // Usage
      usageTitle: "사용법",
      usageDescription:
        '실행 시 "시작" 버튼이 있는 소개 화면이 표시됩니다. 클릭하면 <strong>게시물 다운로더</strong>, <strong>크리에이터 다운로더</strong>, <strong>설정</strong>, <strong>도움말</strong>의 네 가지 탭이 있는 메인 인터페이스로 들어갑니다. 앱 내 도움말 탭에는 포괄적인 사용자 매뉴얼이 포함되어 있습니다.',
      gettingStarted: "시작하기",
      postDownloaderTab: "게시물 다운로더 탭",
      creatorDownloaderTab: "크리에이터 다운로더 탭",
      settingsTab: "설정 탭",
      helpTab: "도움말 탭",
  
      // Screenshots
      screenshotsTitle: "스크린샷",
      postDownloaderTabCaption: "게시물 다운로더 탭",
      creatorDownloaderTabCaption: "크리에이터 다운로더 탭",
      settingsTabCaption: "설정 탭",
  
      // Releases
      releasesTitle: "릴리스",
      downloadLatestRelease: "최신 릴리스 다운로드",
  
      // Support & Contributing
      supportTitle: "지원",
      contributingTitle: "기여",
  
      // License & Dependencies
      licenseTitle: "라이선스",
      dependenciesTitle: "의존성",
  
      // SourceForge
      downloadFromSourceForge: "SourceForge에서 다운로드",
  
      // Footer
      developedBy: "개발자:",
      supportOnKofi: "Ko-fi에서 지원",
  
      // Language Selector
      languageSelector: "언어",
  
      // Usage steps
      usageStep1: "애플리케이션은 지정된 저장 위치에 기본 디렉토리(<code>Downloads</code>, <code>Cache</code>, <code>Other Files</code>)를 생성합니다.",
      usageStep2: "Kemono.cr, Coomer.st, Pawchive.pw 콘텐츠에 접근하려면 활성 인터넷 연결이 필요합니다.",
      usageStep3: "자세한 지침과 문제 해결 팁은 도움말 탭을 참조하세요.",
      postDownloaderStep1:
        "\"게시물 URL 입력\" 필드에 게시물 URL(예: <code>https://kemono.cr/patreon/user/123456789/post/123456789</code> 또는 <code>https://coomer.st/onlyfans/user/123456789/post/123456789</code>)을 입력합니다.",
      postDownloaderStep2: '"대기열에 추가"를 클릭하여 목록에 추가합니다.',
      postDownloaderStep3:
        "눈 아이콘을 클릭하여 파일을 보고, 유형(예: JPG, ZIP)으로 필터링하고, 다운로드할 파일을 선택합니다.",
      postDownloaderStep4: '"다운로드"를 클릭하여 시작하고, 진행 표시줄과 콘솔로 진행 상황을 모니터링합니다.',
      creatorDownloaderStep1:
        "\"크리에이터 URL 입력\" 필드에 크리에이터 URL(예: <code>https://kemono.cr/patreon/user/123456789</code> 또는 <code>https://coomer.st/onlyfans/user/123456789</code>)을 입력합니다.",
      creatorDownloaderStep2: '"대기열에 추가"를 클릭하여 목록에 추가합니다.',
      creatorDownloaderStep3:
        "눈 아이콘을 클릭하여 게시물을 가져오고, 옵션(메인 파일, 첨부 파일, 콘텐츠 이미지)을 구성하고, 게시물을 선택합니다.",
      creatorDownloaderStep4: '"다운로드"를 클릭하여 시작하고, 인터페이스를 통해 진행 상황을 추적합니다.',
      settingsStep1: "다운로드를 위한 폴더 이름과 저장 디렉토리를 설정합니다.",
      settingsStep2: "슬라이더 또는 스핀박스를 사용하여 동시 다운로드 수(1-20)를 조정합니다.",
      settingsStep3: '"변경 사항 적용"을 클릭하여 저장합니다.',
      helpTabDesc: "도움말 탭으로 이동하여 자세한 가이드, 예제 및 지원 정보를 읽습니다.",
  
      // Releases
      releasesWindows: "<strong>Windows</strong>: 포터블 <code>.exe</code>와 <code>.msi</code> 설치 프로그램은 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>에서 받을 수 있습니다.",
      releasesMacOS:
        "<strong>macOS</strong>: Apple Silicon용 및 Intel용 <code>.dmg</code>는 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>에서 받을 수 있습니다.",
      releasesLinux:
        "<strong>Linux</strong>: <code>.deb</code>(Debian/Ubuntu용), <code>.rpm</code>(Fedora/Red Hat용), <code>.pkg.tar.zst</code>(Arch용) 패키지는 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a>에서 받을 수 있습니다.",
      releasesDesc:
        "<a href=\"https://github.com/VoxDroid/KemonoDownloader/releases\" target=\"_blank\">GitHub 릴리스 페이지</a>에는 각 버전의 릴리스 노트와 소스 코드가 있습니다. Briefcase로 소스에서 빌드하는 것은 무료이며 모든 플랫폼에서 작동합니다.",
  
      // Support
      supportDesc: "도움을 받는 방법, 문제 보고 또는 프로젝트 개발 지원에 대한 자세한 내용은 <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/SUPPORT.md\" target=\"_blank\">지원 페이지</a>를 참조하세요.",
      supportInApp: "<strong>앱 내 도움말</strong>: 도움말 탭에는 포괄적인 사용자 매뉴얼이 포함되어 있습니다.",
      supportGitHub: "<strong>GitHub 토론</strong>: <a href=\"https://github.com/VoxDroid/KemonoDownloader/discussions\" target=\"_blank\">토론 탭</a>에서 커뮤니티와 교류하세요.",
      supportBugs: "<strong>버그 신고</strong>: <a href=\"https://github.com/VoxDroid/KemonoDownloader/issues\" target=\"_blank\">이슈 페이지</a>에서 이슈를 열어주세요.",
      supportDevelopment: "<strong>개발 지원</strong>: <a href=\"https://ko-fi.com/izeno\" target=\"_blank\">Ko-fi에서 커피를 사주세요</a>.",
  
      // Contributing
      contributingDesc:
        "케모노 다운로더는 오픈 소스이며, 기여를 권장합니다! 참여 방법, 풀 리퀘스트 제출 및 기능 제안에 대한 자세한 내용은 <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/CONTRIBUTING.md\" target=\"_blank\">기여 가이드라인</a>을 읽어보세요. 모든 기여자는 <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/CODE_OF_CONDUCT.md\" target=\"_blank\">행동 강령</a>을 준수해야 합니다.",
      contributingStep1: "<a href=\"https://github.com/VoxDroid/KemonoDownloader\" target=\"_blank\">GitHub</a>에서 저장소를 포크합니다.",
      contributingStep2: "기능 또는 수정을 위한 브랜치를 만듭니다.",
      contributingStep3: "변경 사항에 대한 명확한 설명과 함께 풀 리퀘스트를 제출합니다.",
      contributingStep4: "코딩 표준을 준수하고 변경 사항을 철저히 테스트합니다.",
  
      // License & Dependencies
      licenseDesc:
        "이 프로젝트는 <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/LICENSE\" target=\"_blank\">MIT 라이선스</a>에 따라 라이선스가 부여됩니다. 라이선스 조건에 따라 자유롭게 사용, 수정 및 배포하세요.",
      dependenciesDesc: "소스에서 빌드하려면 다음 Python 패키지를 설치하세요:",
      dependencyPyQt6: "<code>PyQt6</code>(GUI용)",
      dependencyRequests: "<code>requests</code>(HTTP 요청용)",
      dependencyBS4: "<code>beautifulsoup4</code>(HTML 파싱용)",
      dependencyQtAwesome: "<code>qtawesome</code>(아이콘용)",
      dependencyBriefcase: "<code>briefcase</code>(앱 패키징용)",
      dependencyPySocks: "<code>PySocks</code>(SOCKS 및 Tor 프록시용)",
      dependencyFakeUserAgent: "<code>fake-useragent</code>(브라우저 사용자 에이전트용)",
      dependencyPackaging: "<code>packaging</code>(업데이트 확인용)",
      dependenciesNote:
        "이 패키지는 모두 <code>requirements.txt</code>에 포함되어 있습니다. <code>python -m pip install -r requirements.txt</code>로 설치하세요.",

      // Contributors
      contributorsTitle: "기여자",
      contributorsDesc: "Kemono Downloader를 오늘날의 모습으로 만들어준 놀라운 기여자들에게 엄청난 감사를 드립니다.",
      viewAllContributors: "모든 기여자 보기",
      starHistoryTitle: "스타 기록",

      english: "영어",
      japanese: "일본어",
      korean: "한국어",
      chinese: "중국어(간체)",
    },
    "zh-cn": {
      // Legacy notice and Pawchive Downloader
      legacyBadge: "旧版",
      legacyBanner: "KemonoDownloader 5.16.0 是最终版本。来认识它的继任者 <strong>Pawchive Downloader</strong>",
      pawchiveKicker: "继任者",
      pawchiveTitle: "认识 Pawchive Downloader",
      pawchiveLead: "KemonoDownloader 现已成为旧版项目，5.16.0 是它的最终版本。Pawchive Downloader 作为适用于 Windows、macOS、Linux 和 Android 的原生应用从零重写，可以从 Pawchive、Kemono 和 Coomer 下载，并提供更多功能。",
      pawchivePoint1: "<i class=\"fas fa-feather\"></i> 体积从 54–82 MB 降到约 6 MB",
      pawchivePoint2: "<i class=\"fas fa-link\"></i> 下载帖子中分享的 Mega、Google Drive、Dropbox、Pixeldrain、GoFile 和 MediaFire 链接",
      pawchivePoint3: "<i class=\"fas fa-redo\"></i> 断点续传，并校验每个文件的 SHA-256",
      pawchivePoint4: "<i class=\"fas fa-server\"></i> 发现媒体服务器宕机时，提供改存缩略图或稍后重试",
      pawchivePoint5: "<i class=\"fas fa-bell\"></i> 创作者搜索、带通知的关注列表、托盘运行和 9 种语言",
      pawchivePoint6: "<i class=\"fas fa-images\"></i> 离线浏览所有已下载内容的媒体库，以及把下载交给应用的浏览器扩展",
      pawchiveGithub: "在 GitHub 上查看 Pawchive Downloader",
      pawchiveNote: "KemonoDownloader 将继续保留并保持开源，但新功能和网站更新现在都在 Pawchive Downloader 中进行。<a href=\"https://github.com/VoxDroid/KemonoDownloader#moving-to-pawchive-downloader\" target=\"_blank\">查看完整对比</a>。",
      releasesFinal: "<strong>5.16.0 是 KemonoDownloader 的最终版本。</strong>新版本由它的继任者 <a href=\"#pawchive\">Pawchive Downloader</a> 提供。",

      // Header
      appTitle: "Kemono 下载器",
      appDescription: "一个用 PyQt6 构建的跨平台 Python 应用程序，用于从 Kemono.cr、Coomer.st 和 Pawchive.pw 下载内容",
      githubRepo: "GitHub 仓库",

      // Overview
      overviewTitle: "概述",
      overviewDescription:
        'Kemono 下载器是一个用 PyQt6 构建的跨平台 Python 桌面应用程序，旨在从 <a href="https://kemono.cr" target="_blank">Kemono.cr</a>、<a href="https://coomer.st" target="_blank">Coomer.st</a> 和 <a href="https://pawchive.pw" target="_blank">Pawchive.pw</a> 下载内容。这个工具允许用户从 Patreon、Fanbox 和其他服务中归档单个帖子或整个创作者资料，支持各种文件类型，具有可自定义的设置和高级功能。',

      // Important Notices
      importantNoticesTitle: "重要通知",
      disclaimerTitle: "免责声明",
      disclaimerText1:
        "KemonoDownloader 是一个仅供个人和教育使用的工具，用于协助用户从 Kemono.cr、Coomer.st 和 Pawchive.pw 下载内容。本项目的维护者<strong>不认可或支持未经授权分发受版权保护的材料</strong>。用户有责任确保他们有合法权利访问和下载 Kemono.cr、Coomer.st 和 Pawchive.pw 的内容，并遵守所有适用的法律，以及原始平台（如 Patreon、Pixiv Fanbox、Gumroad）的服务条款。",
      disclaimerText2:
        "<strong>将此工具用于侵犯创作者权利、违反版权法或违反服务条款是严格禁止的。</strong>维护者不对 KemonoDownloader 的任何滥用或由此使用引起的任何后果负责，包括但不限于法律行动、财务损失或对第三方的损害。",
  
      ethicalUseTitle: "道德使用指南",
      ethicalUseText1:
        "KemonoDownloader 与来自 Kemono.cr、Coomer.st 和 Pawchive.pw 的内容互动，这些内容可能最初发布在付费平台如 Patreon、Pixiv Fanbox 和 Gumroad 上。许多这些平台上的创作者依赖付费订阅来维持生计。未经许可下载和重新分发他们的内容可能会损害他们继续创作的能力。",
      ethicalUseText2: "我们强烈鼓励用户：",
      ethicalUseList1: "负责任地使用 KemonoDownloader，仅用于他们有合法权利访问的内容。",
      ethicalUseList2:
        "直接支持创作者，通过 Patreon、Pixiv Fanbox 或 Gumroad 等平台的官方渠道订阅。",
      ethicalUseList3: "避免重新分发下载的内容，因为这可能违反版权法并损害创作者。",
  
      risksTitle: "风险和限制",
      risksLegalTitle: "法律风险",
      risksLegalText:
        "从 Kemono.cr 下载内容可能违反版权法或原始平台的条款。用户承担使用此工具的所有法律风险。",
      risksDependencyTitle: "对 Kemono.cr、Coomer.st 和 Pawchive.pw 的依赖",
      risksDependencyText:
        "KemonoDownloader 依赖 Kemono.cr、Coomer.st 和 Pawchive.pw，这些站点有不一致的更新和停机历史。如果这些站点不可用，此工具将失去功能。",
      risksRateLimitsTitle: "速率限制和错误",
      risksRateLimitsText:
        "Kemono.cr 可能施加速率限制或其他限制，影响下载性能。维护者无法保证对 Kemono.cr 内容的无中断访问。",
  
      communityTitle: "社区标准",
      communityText1:
        '我们致力于为 KemonoDownloader 建立一个欢迎和尊重的社区。请阅读我们的 <a href="https://github.com/VoxDroid/KemonoDownloader/blob/main/CODE_OF_CONDUCT.md" target="_blank">行为准则</a> 以了解我们对所有贡献者和用户的期望标准。关键点包括：',
      communityList1: "尊重创作者的知识产权。",
      communityList2:
        "避免使用 KemonoDownloader 从事非法活动，如未经授权分发受版权保护的材料。",
      communityList3:
        '通过 GitHub、SourceForge 或通过标记为 "行为准则违规" 的私有问题向维护者报告任何违反行为准则的情况。',
  
      // Features
      featuresTitle: "功能",
      featurePostDownloading: "帖子下载",
      featurePostDownloadingDesc: "使用其 URL 从特定 Kemono.cr 帖子下载文件。",
      featureCreatorArchiving: "创作者归档",
      featureCreatorArchivingDesc: "通过一次点击下载创作者资料的所有帖子和文件。",
      featureFileTypeSupport: "文件类型支持",
      featureFileTypeSupportDesc: "处理图像（JPG、PNG、GIF）、视频（MP4）、归档（ZIP、7Z）、PDF 等。",
      featureConcurrentDownloads: "并发下载",
      featureConcurrentDownloadsDesc: "调整同时下载的数量（1-20）以获得最佳性能。",
      featureFileDeduplication: "文件去重",
      featureFileDeduplicationDesc: "使用 URL 哈希防止冗余下载。",
      featureImagePreviews: "图像预览",
      featureImagePreviewsDesc: "在下载前预览图像以验证内容。",
      featureDetailedLogging: "详细日志记录",
      featureDetailedLoggingDesc: "使用应用程序控制台跟踪进度和排除故障。",
      featureCrossPlatformUI: "跨平台 UI",
      featureCrossPlatformUIDesc: "使用 PyQt6 构建现代、直观的界面，兼容多个操作系统。",
      featureMediaPlayback: "媒体播放",
      featureMediaPlaybackDesc: "使用内置播放控件预览视频和 GIF。",
      featureMultilingualSupport: "多语言支持",
      featureMultilingualSupportDesc: "动态切换英语、日语、韩语和简体中文。",
      featureAutomaticUpdates: "自动更新",
      featureAutomaticUpdatesDesc: "在启动时检查新版本，并可选择通知。",
      featureCustomizableSettings: "可自定义设置",
      featureCustomizableSettingsDesc: "根据您的偏好定制保存目录、文件夹名称、通知和主题。",
      featureDownloadHistory: "下载历史",
      featureDownloadHistoryDesc: "查看每个已完成下载的文件数、大小和状态，重新打开其文件夹，并一键重新加入队列。",
      featureFavorites: "收藏夹",
      featureFavoritesDesc: "收藏帖子和创作者、添加备注、查看上次下载时间，并导入或导出你的列表。",
      featureSmoothInterface: "流畅的界面",
      featureSmoothInterfaceDesc: "即时启动、选项卡之间交叉淡入淡出、平滑滚动与进度条。",
      featurePreviewOnly: "仅预览检测",
      featurePreviewOnlyDesc: "对于只剩预览图的文件，会说明原因并跳过或保存预览图，而不是下载失败。",
      featureDownloadReports: "清晰的下载结果",
      featureDownloadReportsDesc: "每次下载结束时显示已下载、仅预览、服务器上不存在和失败的文件数量。",
      featureCrashProtection: "防崩溃",
      featureCrashProtectionDesc: "发生意外错误时不会关闭应用，而是显示可供报告的详细信息。",
  
      // Installation
      installationTitle: "安装",
      installationDescription: "Kemono 下载器现在使用 <a href=\"https://briefcase.readthedocs.io/\" target=\"_blank\">Briefcase</a> 打包，使其更容易作为本机应用程序运行或分发到平台。您可以从源代码构建或使用预编译二进制文件（如果可用）。",
      buildingWithBriefcase: "使用 Briefcase 构建（所有平台）",
      preCompiledBinaries: "预编译二进制文件",
      installStep1: "确保您的系统上安装了 <strong>Python 3.9+</strong>（Windows、macOS、Linux）。",
      installStep2: "克隆此仓库：<br><pre><code class=\"language-bash\">git clone https://github.com/VoxDroid/KemonoDownloader.git\ncd KemonoDownloader</code></pre>",
      installStep3: "创建并激活虚拟环境，然后安装依赖项（已包含 Briefcase）：<br><pre><code class=\"bash\">python -m venv .venv\n.venv\\Scripts\\activate        # Windows\nsource .venv/bin/activate     # macOS / Linux\npython -m pip install -r requirements.txt</code></pre>",
      installStep4: "在 Linux 上，Qt 6.5+ 还需要 <code>xcb-cursor</code> 库。如果启动时出现 <code>Could not load the Qt platform plugin \"xcb\"</code> 错误，请安装它：<ul><li><strong>Debian/Ubuntu/Mint</strong>：<code>sudo apt install libxcb-cursor0</code></li><li><strong>Fedora/RHEL</strong>：<code>sudo dnf install xcb-util-cursor</code></li><li><strong>Arch</strong>：<code>sudo pacman -S xcb-util-cursor</code></li><li><strong>openSUSE</strong>：<code>sudo zypper install libxcb-cursor0</code></li></ul>",
      installStep5: "构建应用程序：<br><ul><li><strong>Windows</strong>： <code>briefcase build windows</code></li><li><strong>macOS</strong>： <code>briefcase build macos</code></li><li><strong>Linux</strong>： <code>briefcase build linux</code></li></ul>",
      installStep6: "运行应用程序：<br><ul><li><strong>直接从源代码运行</strong>（推荐）：<code>briefcase dev</code></li><li><strong>Windows</strong>： <code>briefcase run windows</code></li><li><strong>macOS</strong>： <code>briefcase run macos</code></li><li><strong>Linux</strong>： <code>briefcase run linux</code></li></ul>",
      installNote: "注意",
      installNoteText: "需要互联网连接来从 Kemono.cr、Coomer.st 和 Pawchive.pw 获取内容。",
      installWindows: "<strong>Windows</strong>：从 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi 商店</a> 下载便携版 <code>.exe</code> 或 <code>.msi</code> 安装程序。运行 msi 安装程序或使用便携版进行无设置运行。",
      installMacOS: "<strong>macOS</strong>：从 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi 商店</a> 下载适用于 Apple Silicon（arm64）或 Intel（x86_64）的 <code>.dmg</code>。打开 DMG，将应用程序拖到“应用程序”文件夹，然后启动。",
      installLinux: "<strong>Linux</strong>：从 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi 商店</a> 下载 <code>.deb</code>（Debian/Ubuntu）、<code>.rpm</code>（Fedora/Red Hat）或 <code>.pkg.tar.zst</code>（Arch）软件包。安装软件包，然后启动应用程序。",
  
      // Usage
      usageTitle: "使用",
      usageDescription: "启动后，您将看到一个介绍屏幕，带有 \"Launch\" 按钮。点击它进入主界面，包含四个选项卡：<strong>Post Downloader</strong>、<strong>Creator Downloader</strong>、<strong>Settings</strong> 和 <strong>Help</strong>。应用程序内 Help 选项卡包含全面的用户手册。",
      gettingStarted: "入门",
      usageStep1: "应用程序会在指定的保存位置创建默认目录（<code>Downloads</code>、<code>Cache</code>、<code>Other Files</code>）。",
      usageStep2: "确保有活跃的互联网连接来访问 Kemono.cr、Coomer.st 和 Pawchive.pw 内容。",
      usageStep3: "探索 Help 选项卡以获取详细说明和故障排除提示。",
      postDownloaderTab: "Post Downloader 选项卡",
      postDownloaderStep1: "在 \"Enter post URL\" 字段中输入帖子 URL（例如，<code>https://kemono.cr/patreon/user/123456789/post/123456789</code> 或 <code>https://coomer.st/onlyfans/user/123456789/post/123456789</code>）。",
      postDownloaderStep2: "点击 \"Add to Queue\" 将其添加到列表中。",
      postDownloaderStep3: "点击眼睛图标查看文件，按类型过滤（例如，JPG、ZIP），并选择要下载的文件。",
      postDownloaderStep4: "点击 \"Download\" 开始，并使用进度条和控制台监控进度。",
      creatorDownloaderTab: "Creator Downloader 选项卡",
      creatorDownloaderStep1: "在 \"Enter creator URL\" 字段中输入创作者 URL（例如，<code>https://kemono.cr/patreon/user/123456789</code> 或 <code>https://coomer.st/onlyfans/user/123456789</code>）。",
      creatorDownloaderStep2: "点击 \"Add to Queue\" 将其添加到列表中。",
      creatorDownloaderStep3: "点击眼睛图标获取帖子，配置选项（Main File、Attachments、Content Images），并选择帖子。",
      creatorDownloaderStep4: "点击 \"Download\" 开始，并通过界面跟踪进度。",
      settingsTab: "Settings 选项卡",
      settingsStep1: "设置下载的文件夹名称和保存目录。",
      settingsStep2: "使用滑块或 spinbox 调整同时下载（1-20）。",
      settingsStep3: "点击 \"Apply Changes\" 保存。",
      helpTab: "Help 选项卡",
      helpTabDesc: "导航到 Help 选项卡阅读详细指南、示例和支持信息。",
  
      // Screenshots
      screenshotsTitle: "截图",
      postDownloaderTabCaption: "Post Downloader 选项卡",
      creatorDownloaderTabCaption: "Creator Downloader 选项卡",
      settingsTabCaption: "Settings 选项卡",
  
      // Releases
      releasesTitle: "发布",
      releasesWindows: "<strong>Windows</strong>：便携版 <code>.exe</code> 和 <code>.msi</code> 安装程序可在 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a> 获取。",
      releasesMacOS: "<strong>macOS</strong>：适用于 Apple Silicon 和 Intel 的 <code>.dmg</code> 可在 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a> 获取。",
      releasesLinux: "<strong>Linux</strong>：<code>.deb</code>（Debian/Ubuntu）、<code>.rpm</code>（Fedora/Red Hat）和 <code>.pkg.tar.zst</code>（Arch）软件包可在 <a href=\"https://ko-fi.com/izeno/shop\" target=\"_blank\">Ko-fi</a> 获取。",
      releasesDesc: "<a href=\"https://github.com/VoxDroid/KemonoDownloader/releases\" target=\"_blank\">GitHub Releases 页面</a> 提供每个版本的发布说明和源代码。使用 Briefcase 从源代码构建是免费的，并且适用于所有平台。",
      downloadLatestRelease: "下载最新发布",
  
      // Support & Contributing
      supportTitle: "支持",
      supportDesc: "有关获取帮助、报告问题或支持项目开发的途径，请参阅 <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/SUPPORT.md\" target=\"_blank\">Support 页面</a>。",
      supportInApp: "<strong>应用程序内帮助</strong>：Help 选项卡包含全面的用户手册。",
      supportGitHub: "<strong>GitHub 讨论</strong>：在 <a href=\"https://github.com/VoxDroid/KemonoDownloader/discussions\" target=\"_blank\">Discussions 选项卡</a> 与社区互动。",
      supportBugs: "<strong>报告错误</strong>：在 <a href=\"https://github.com/VoxDroid/KemonoDownloader/issues\" target=\"_blank\">Issues 页面</a> 打开问题。",
      supportDevelopment: "<strong>支持开发</strong>：<a href=\"https://ko-fi.com/izeno\" target=\"_blank\">在 Ko-fi 上给我买杯咖啡</a>。",
      contributingTitle: "贡献",
      contributingDesc: "Kemono Downloader 是开源的，欢迎贡献！请阅读我们的 <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/CONTRIBUTING.md\" target=\"_blank\">Contributing Guidelines</a> 以获取详细信息，了解如何参与、提交拉取请求和建议功能。所有贡献者都必须遵守我们的 <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/CODE_OF_CONDUCT.md\" target=\"_blank\">Code of Conduct</a>。",
      contributingStep1: "在 <a href=\"https://github.com/VoxDroid/KemonoDownloader\" target=\"_blank\">GitHub</a> 上分叉仓库。",
      contributingStep2: "为您的功能或修复创建分支。",
      contributingStep3: "提交包含您的更改清晰描述的拉取请求。",
      contributingStep4: "遵守编码标准并彻底测试您的更改。",
  
      // License & Dependencies
      licenseTitle: "许可证",
      licenseDesc: "此项目根据 <a href=\"https://github.com/VoxDroid/KemonoDownloader/blob/main/LICENSE\" target=\"_blank\">MIT License</a> 获得许可。自由使用、修改和分发它根据许可证条款。",
      dependenciesTitle: "依赖项",
      dependenciesDesc: "要从源代码构建，请安装以下 Python 包：",
      dependencyPyQt6: "<code>PyQt6</code>（用于 GUI）",
      dependencyRequests: "<code>requests</code>（用于 HTTP 请求）",
      dependencyBS4: "<code>beautifulsoup4</code>（用于 HTML 解析）",
      dependencyQtAwesome: "<code>qtawesome</code>（用于图标）",
      dependencyBriefcase: "<code>briefcase</code>（用于应用程序打包）",
      dependencyPySocks: "<code>PySocks</code>（用于 SOCKS 和 Tor 代理）",
      dependencyFakeUserAgent: "<code>fake-useragent</code>（用于浏览器用户代理）",
      dependencyPackaging: "<code>packaging</code>（用于检查更新）",
      dependenciesNote: "这些依赖项都已列在 <code>requirements.txt</code> 中，使用 <code>python -m pip install -r requirements.txt</code> 安装即可。",
  
      // Footer
      developedBy: "由",
      supportOnKofi: "在 Ko-fi 上支持",
      downloadFromSourceForge: "从 SourceForge 下载",

      // Language selector, contributors and star history
      languageSelector: "语言",
      contributorsTitle: "贡献者",
      contributorsDesc: "衷心感谢所有出色的贡献者，是他们帮助 Kemono Downloader 成为今天的样子。",
      viewAllContributors: "查看所有贡献者",
      starHistoryTitle: "Star 历史",

      // Language names
      english: "英语",
      japanese: "日语",
      korean: "韩语",
      chinese: "中文 (简体)",
    },
  }
  
  // Initialize language
  let currentLanguage = localStorage.getItem("language") || "en"
  
  // Function to set the language
  function setLanguage(lang) {
    if (!translations[lang]) {
      console.error(`Language ${lang} not supported`)
      return
    }
  
    currentLanguage = lang
    localStorage.setItem("language", lang)
  
    // Update all translatable elements
    document.querySelectorAll("[data-i18n]").forEach((element) => {
      const key = element.getAttribute("data-i18n")
      if (translations[lang][key]) {
        if (element.tagName === "INPUT" && element.type === "placeholder") {
          element.placeholder = translations[lang][key]
        } else if (element.tagName === "IMG") {
          element.alt = translations[lang][key]
        } else {
          element.innerHTML = translations[lang][key]
        }
      }
    })
  
    // Update language selector display
    document.getElementById("current-language").textContent = translations[lang].languageSelector
  
    // Update document title
    document.title = translations[lang].appTitle
  
    // Add active class to current language in dropdown
    document.querySelectorAll(".language-dropdown-item").forEach((item) => {
      if (item.getAttribute("onclick").includes(lang)) {
        item.classList.add("active")
      } else {
        item.classList.remove("active")
      }
    })
  }
  
  // Initialize language on page load
  document.addEventListener("DOMContentLoaded", () => {
    setLanguage(currentLanguage)
  })
  
  // Export for use in other scripts
  window.i18n = {
    setLanguage,
    getCurrentLanguage: () => currentLanguage,
    getTranslation: (key) => {
      return translations[currentLanguage][key] || key
    },
  }
  