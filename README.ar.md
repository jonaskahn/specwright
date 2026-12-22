<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>حوّل أفكارك إلى مواصفات معتمدة ومهام وخطط تنفيذ.</strong><br />
  سبع مهارات لوكلاء البرمجة. يُحفظ العمل في ملفات يمكنك قراءتها ومقارنتها وإيداعها في Git.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <strong>العربية</strong> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

## عرض توضيحي

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## التثبيت

```sh
# macOS وLinux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# Skills CLI (يتطلب Node)
npx skills add jonaskahn/specwright -g
```

تسألك سكربتات التثبيت عن الوكلاء الذين تريد التثبيت لهم، وتطبّق التثبيت افتراضيًا على جميع مشاريعك.
استخدم `--project` أو `-Project` للتثبيت في المشروع الحالي فقط. أعد التشغيل للترقية.

**المتطلبات:** Python 3.10+ وGit، مع الاكتفاء بالمكتبة القياسية في Python. تحتاج وحدة التحكم المحلية
إلى Node 24+. أما سكربتات التثبيت نفسها فلا تحتاج إلى Python ولا إلى Node.
راجع [خيارات التثبيت](docs/install.md) لتثبيت إصدار محدد وللإضافات الخاصة بـ Claude Code.

## الاستخدام

في مستودعك، اطلب من وكيل البرمجة:

```text
start a spec for the refunds flow
```

ينشئ Specwright المجلد `.specwright/`، ويسألك عن النطاق وتفضيلات العمل،
ثم يرافقك عبر الغاية وتقسيم الميزات والمواصفات والمهام.
أنت من يعتمد الغاية والتقسيم والميزات، ويؤكد المهام قبل التخطيط.

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="محادثة نموذجية من فكرة الاسترداد إلى ميزات معتمدة" width="920" />
</p>

تابع بلغتك الطبيعية، أو استخدم `/sw-start` و`/sw-craft` وبقية أسماء المهارات:

```text
import these docs
continue
accept FEAT-001
plan FEAT-001
verify FEAT-001
change FEAT-001: allow refunds up to 30 days
open the console
publish FEAT-001 to Jira
resume REF:FEAT-004
```

عندما تكون الخطة جاهزة، سلّم الملف `plans/prompts/SESSION-1.md` إلى وكيل البرمجة.
شغّل موجّه جلسة واحدًا في كل مرة؛ يتضمن كل موجّه فحوصات وأوامر لتسجيل التقدّم.
بعد التنفيذ استخدم `verify FEAT-001` للتحقق من أدلة الإنجاز.

## كيف يعمل

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="دورة حياة الميزة: التشكيل والمواصفات والاعتماد والتخطيط والنشر الاختياري" width="920" />
</p>

- **الميزات (Features)** تحدد النتائج ومعايير القبول والقواعد والقيود.
- **المهام (Tasks)** تربط أعمال التنفيذ بمعايير القبول.
- **الخطط (Plans)** تسمّي الملفات والتغييرات والفحوصات وموجّهات برمجة بحجم جلسة واحدة.
- **المجموعات (Groups)** تنظّم الميزات المترابطة، و**المراحل (milestones)** تحدد ترتيب التسليم، و**الوسوم (tags)** تصنّف العمل.
- **الاعتمادات** مرتبطة بالمحتوى بعينه. وقد يستلزم التغيير اعتمادًا جديدًا.
- **الإنجاز** يتطلب نتائج فحوصات مسجّلة وتحققًا مقابل تعريف الإنجاز (Definition of Done).

تتقدم كل ميزة باستقلال. يكتب Specwright المواصفات والخطط،
وينفّذ وكيل البرمجة العمل ويشغّل الفحوصات. النشر إلى نظام التتبّع اختياري،
ويتطلب طلبًا صريحًا وتجربة جافة وتأكيدًا جديدًا.

### `sw-start` — الإعداد والاستئناف

ينشئ مساحة العمل ويقرأ الحالة المحفوظة ويوجّه الطلبات. استخدمه لتحديد الحزمة التقنية
وتنظيم المشاريع والمراحل أو لاستئناف ميزة بعينها. يدفع `continue` النطاق الحالي إلى الأمام،
بينما يستهدف `resume REF:FEAT-004` ذلك العنصر.

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="استئناف ميزة محددة من حالتها المحفوظة" width="920" />
</p>

### `sw-craft` — تحديد العمل

يستورد المواد المصدرية ويحلل السلوك الحالي ويوضّح الغاية ويقسّم النطاق إلى ميزات.
يكتب معايير القبول والقواعد والمخططات والمهام، ثم يطلب اعتمادك.
تبقى الأسئلة غير المجابة ظاهرة، وتضيف المراجعة الكاملة مراجعين مستقلين.

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="تحليل سلوك الاسترداد الحالي قبل كتابة التغييرات" width="920" />
</p>

### `sw-forge` — التخطيط والتحقق

يحوّل الميزات المعتمدة والمهام المؤكدة إلى خطط على مستوى الملفات وموجّهات `SESSION-n.md`.
يسجّل تقدّم التنفيذ ويتحقق من أدلة الإنجاز.
اطلب `plan FEAT-001`، ثم `verify FEAT-001` بعد جلسات البرمجة.

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="تأكيد الحزمة التقنية وإنشاء خطة تنفيذ مع موجّهات الجلسات" width="920" />
</p>

### `sw-ship` — النشر إلى نظام التتبّع

ينشر الميزات والمهام المعتمدة إلى Jira أو GitHub أو GitLab عند الطلب.
اختر الميزات أو المهام أو كليهما، وراجع التغييرات المقترحة، ثم أكّد النشر.

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="مراجعة التجربة الجافة للنشر وتأكيدها" width="920" />
</p>

### `sw-view` — التصفح واتخاذ القرار

اكتب `open the console` لفتح واجهة ويب محلية على `http://127.0.0.1:4173`.
تصفّح العمل والاعتماديات وقابلية التتبّع، وأجب عن الأسئلة، واعتمد الميزات، وأكّد المهام.
تخضع الإجراءات لقواعد التحقق نفسها التي تخضع لها سكربتات الوكيل، وتتحدّث البيانات أثناء عمل الوكلاء.

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="تشغيل وحدة التحكم المحلية بالبيانات الحالية لمساحة العمل" width="920" />
</p>

### `sw-proof` — توليد اختبارات يدوية

شغّل `/sw-proof FEAT-001` أو `/sw-proof refunds` لتوليد حالات اختبار يدوية من الميزات المعتمدة.
الناتج بصيغة CSV أو JSON، وتعرض وحدة التحكم تغطية المعايير والثغرات.
لا تعمل هذه المهارة إلا عند طلبها.

### `sw-explain` — شرح أي عنصر

شغّل `/sw-explain FEAT-001` لتحصل على إجابات للقراءة فقط عن ماذا ولماذا وماذا لو حول أي عنصر: حالته، وخطوته التالية، وما يساعد، وما ينقص.

## مساحة العمل المولَّدة

تُحفظ المواصفات في مجلد `.specwright/` داخل مشروعك:

```text
your-repo/.specwright/
├── INDEX.md                         # لوحة العمل والخطوات التالية
├── inputs/
│   ├── sources/                     # المواد المستوردة
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # خريطة المصادر
│   └── ideas/                       # ملخصات الأفكار
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # المواصفة والمهام وأدلة الإنجاز
│   ├── FEAT-001.card.md             # ملخص الميزة
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # سجلات المراجعة
│   └── diagrams/                    # مخططات SVG
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # سياق الجلسة التالية للوكيل
    ├── generated/                   # رسوم وبيانات وتقارير يُعاد توليدها؛ تُتجاهل
    └── run/                         # ملفات تشغيل مؤقتة؛ تُتجاهل
```

تحتوي المجلدات على لوحات `INDEX.md` مولَّدة. وفي مساحة العمل متعددة المشاريع، يملك كل مشروع
شجرته الخاصة تحت `.specwright/projects/<SCOPE>/`. وتتتبّع المراجع بين المشاريع،
مثل `API:FEAT-003`، اعتماديات البناء أو العقود المشتركة.

## الإعدادات

اطلب بلغتك الطبيعية: `make the process light` أو `lock the stack` أو `keep the spec local`.
ويمكن أيضًا تغيير إعدادات الحوكمة بالأمر `workspace.py governance set <key> <value>`:

- `depth`: ‏`light` (مراجع ناقد واحد لكل ميزة) أو `full` (باني ومختبِر والعدسات والشخصيات التي تحتاجها كل ميزة).
- `signoff`: اعتماد بالاسم، `optional` أو `required`.
- `flow`: أسلوب التسليم `auto` أو `guided` أو `step`.
- `session`: حجم موجّهات البرمجة `small` أو `medium` أو `large`.
- `parallel`: ‏`auto` أو `on` أو `off`.

لنقاط حفظ المواصفات أمر مستقل: `checkpoint.py mode --set push|commit|off` (الافتراضي `push`).

## بنية المشروع

```text
specwright/
├── skills/
│   ├── _shared/                     # بيئة Python المشتركة والمراجع
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   ├── sw-proof/
│   └── sw-explain/
├── commands/                        # أغلفة أوامر الشرطة المائلة
├── console/                         # مصدر وحدة التحكم بـ Svelte
├── templates/                       # قوالب المستندات
├── hooks/                           # خطافات الوكلاء
├── docs/                            # الأدلة والرسوم بصيغة SVG
├── extras/                          # موارد إضافية غير موزّعة
├── tests/                           # اختبارات مكتبة المهارات
├── workshop/
│   ├── tools/                       # التحقق والتغليف والصيانة
│   ├── tests/                       # اختبارات التشغيل والاختبارات الشاملة
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
└── Makefile
```

تتضمن كل مهارة موزّعة نسخة مولَّدة من `skills/_shared/` لتعمل باستقلال.

```sh
make lint        # التنسيق وRuff والتحقق من المستودع
make test        # اختبارات التشغيل ومكتبة المهارات
make console     # فحص الأنواع واختبارات وحدة التحكم (تُشغَّل اختبارات Node 24 في Docker)
```

## المزيد

[التثبيت](docs/install.md) · [الأمان](docs/security.md) ·
[الاصطلاحات](docs/conventions.md) · [المصادر](docs/sources.md) ·
[المسرد](docs/glossary.md)

ترخيص MIT. راجع [LICENSE](LICENSE) و[NOTICE](NOTICE).
