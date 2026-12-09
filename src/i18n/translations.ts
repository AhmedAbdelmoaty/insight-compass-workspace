export type Locale = "en" | "ar";

export const translations = {
  en: {
    brand: "The Analyst AI",
    tagline: "AI data analysis workspace",
    nav: {
      workspace: "Workspace",
      datasets: "Datasets",
      aiAnalyst: "AI Analyst",
      insights: "Insights",
      dashboards: "Dashboards",
      excel: "Excel",
      powerBi: "Power BI",
      settings: "Settings",
    },
    sidebar: { collapse: "Collapse sidebar", expand: "Expand sidebar", open: "Open menu", close: "Close menu", main: "Main navigation" },
    language: { label: "Language", switchTo: "العربية" },
    workspace: {
      eyebrow: "Workspace",
      title: "Welcome to The Analyst AI",
      subtitle: "Bring your data and your questions. Start by uploading a spreadsheet or asking the analyst anything.",
    },
    upload: {
      title: "Upload a dataset",
      hint: "Drag and drop an Excel or CSV file here, or",
      browse: "browse files",
      formats: "Supported: .xlsx, .xls, .csv",
      selected: "Ready to upload",
      remove: "Remove",
      invalid: "This file type isn't supported. Use .xlsx, .xls or .csv.",
    },
    chat: {
      label: "Ask the AI Analyst",
      placeholder: "Ask a question about your data…",
      send: "Send",
      note: "AI analysis is coming soon.",
    },
    comingSoon: "This section is being prepared and will be available soon.",
  },
  ar: {
    brand: "The Analyst AI",
    tagline: "مساحة عمل لتحليل البيانات بالذكاء الاصطناعي",
    nav: {
      workspace: "مساحة العمل",
      datasets: "مجموعات البيانات",
      aiAnalyst: "المحلل الذكي",
      insights: "الرؤى",
      dashboards: "لوحات المعلومات",
      excel: "إكسل",
      powerBi: "Power BI",
      settings: "الإعدادات",
    },
    sidebar: { collapse: "طي الشريط الجانبي", expand: "توسيع الشريط الجانبي", open: "فتح القائمة", close: "إغلاق القائمة", main: "التنقل الرئيسي" },
    language: { label: "اللغة", switchTo: "English" },
    workspace: {
      eyebrow: "مساحة العمل",
      title: "مرحبًا بك في The Analyst AI",
      subtitle: "أحضر بياناتك وأسئلتك. ابدأ برفع جدول بيانات أو اسأل المحلل أي شيء.",
    },
    upload: {
      title: "رفع مجموعة بيانات",
      hint: "اسحب ملف Excel أو CSV وأفلته هنا، أو",
      browse: "تصفح الملفات",
      formats: "الصيغ المدعومة: ‎.xlsx، ‎.xls، ‎.csv",
      selected: "جاهز للرفع",
      remove: "إزالة",
      invalid: "نوع الملف غير مدعوم. استخدم ‎.xlsx أو ‎.xls أو ‎.csv.",
    },
    chat: {
      label: "اسأل المحلل الذكي",
      placeholder: "اطرح سؤالًا عن بياناتك…",
      send: "إرسال",
      note: "التحليل بالذكاء الاصطناعي قادم قريبًا.",
    },
    comingSoon: "هذا القسم قيد الإعداد وسيتوفر قريبًا.",
  },
} as const;

export type Dictionary = (typeof translations)["en"];
