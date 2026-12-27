# ZEEVIP Online Server — Free setup guide (Myanmar)

ဒီ project ကို cloud ပေါ်တင်ဖို့ account ပိုင်ရှင်က Render နဲ့ Neon ကို ကိုယ်တိုင် authorize လုပ်ပေးရပါမယ်။ ChatGPT က သင့်အစား account ဖွင့်ခြင်း၊ password/OTP ဖြည့်ခြင်း၊ deploy အတည်ပြုခြင်း မလုပ်နိုင်ပါ။

## A. Neon database (free tier)
1. https://neon.tech ကိုဖွင့်ပြီး account ဖွင့်/ဝင်ပါ။
2. Create project လုပ်ပြီး project ကို `zeevip` လို့နာမည်ပေးပါ။
3. Dashboard ရဲ့ Connect မှ PostgreSQL connection string ကိုကူးပါ။ `postgresql://...` နဲ့စတဲ့ URL အပြည့်အစုံကို လုံခြုံစွာသိမ်းပါ။

## B. Render web service
1. https://render.com ကိုဖွင့်ပြီး GitHub နဲ့ sign in လုပ်ပါ။
2. ဒီ ZIP ကို ဖြည်ပြီး `zeevip_online` folder ရဲ့ဖိုင်အားလုံးကို GitHub repository အသစ်တစ်ခုထဲ upload လုပ်ပါ။ Repository ကို Private ထားပါ။
3. Render Dashboard → New → Blueprint ကိုရွေးပြီး repository ကိုချိတ်ပါ။ `render.yaml` ကိုဖတ်ပြီး service ဖန်တီးပါ။
4. Environment variables တောင်းလာလျှင် `DATABASE_URL` ထဲ Neon connection string ထည့်ပါ။ `ZEE_ADMIN_TOKEN` အတွက် အောက်က command နဲ့ secret ထုတ်ပြီး ထည့်ပါ။

```bash
python -c "import secrets; print(secrets.token_urlsafe(40))"
```

Secret ကို မည်သူ့ကိုမှ မပို့ပါနဲ့။ ZIP ထဲ၊ GitHub code ထဲ၊ client `ZEEVIPUI.py` ထဲ မထည့်ပါနဲ့။
5. Deploy ပြီး Render ကပေးတဲ့ `https://....onrender.com` URL ကို မှတ်ထားပါ။ `https://....onrender.com/health` ဖွင့်လို့ `{"ok":true,...}` ပြန်ရရင် API အသက်ဝင်နေပါပြီ။ Free service က မသုံးတဲ့အချိန် sleep ဖြစ်နိုင်ပြီး ပထမ request နောက်ကျနိုင်ပါတယ်။

## C. Client ကို Server URL ချိတ်ခြင်း
`ZEEVIPUI.py` ထဲက `ZEE_SERVER_URL` ကို Render URL နဲ့ပြောင်းပါ။ ဥပမာ `https://zeevip-license-api.onrender.com`။ ပြီးရင် Termux မှာ

```bash
pkg install python
pip install requests
python ZEEVIPUI.py
```

ပထမဆုံး run မှာ Admin ထုတ်ပေးတဲ့ key ကို ထည့်ပါ။

## D. Admin commands
Admin လုပ်မယ့် ကိုယ်ပိုင် Termux/PC မှာ `admin.py` နဲ့ `requirements.txt` ကိုထားပြီး

```bash
pip install requests
export ZEE_SERVER_URL='https://YOUR-SERVICE.onrender.com'
export ZEE_ADMIN_TOKEN='YOUR_SECRET'
python admin.py stats
python admin.py create 30
python admin.py devices
python admin.py reset ZEE-KEY-HERE
python admin.py revoke ZEE-KEY-HERE
```

Windows PowerShell မှာ `export` အစား `$env:ZEE_SERVER_URL='...'` နဲ့ `$env:ZEE_ADMIN_TOKEN='...'` သုံးပါ။

## What the device count means
- Total devices: server မှာ လက်ရှိ bind ဖြစ်နေတဲ့ installation/device ID အရေအတွက်
- Online: နောက်ဆုံး ၅ မိနစ်အတွင်း heartbeat ရထားသူ
- Offline: bind ရှိနေသော်လည်း ၅ မိနစ်အတွင်း heartbeat မရသူ

Termux ရဲ့ Android ID ကို ရနိုင်ရင်သုံးပြီး၊ မရရင် app installation ID ကိုသုံးပါတယ်။ Factory reset/reinstall သို့မဟုတ် app data ရှင်းခြင်းက installation ID ပြောင်းနိုင်တဲ့အတွက် ဒီဟာက ၁၀၀% hardware-locked anti-tamper DRM မဟုတ်ပါ။ Key တစ်ခုကို server က device တစ်ခုတည်းနဲ့ bind လုပ်ပေးတာဖြစ်ပါတယ်။
