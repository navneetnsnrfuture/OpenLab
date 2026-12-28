// Curated starting points, not guarantees of continued maintenance or fitness.
export const presets:Record<string,string[]>={
 "Editing":["mltframework/mlt","mifi/lossless-cut","FFmpeg/FFmpeg","OpenShot/openshot-qt","KDE/kdenlive"],
 "Video / film / movie":["FFmpeg/FFmpeg","HandBrake/HandBrake","obsproject/obs-studio","mpv-player/mpv","yt-dlp/yt-dlp"],
 "Animation":["blender/blender","GodotEngine/godot","ManimCommunity/manim","airbnb/lottie-web","Synfig/synfig"],
 "SEO":["GoogleChrome/lighthouse","sitespeedio/sitespeed.io","GoogleChrome/web-vitals","pa11y/pa11y"],
 "Ads / Meta Ads":["facebook/facebook-nodejs-business-sdk","facebook/facebook-python-business-sdk","googleads/google-ads-python","googleads/google-ads-php"],
 "Hosting":["coollabsio/coolify","caprover/caprover","dokku/dokku","caddyserver/caddy","nginx/nginx"],
 "Domains / DNS":["coredns/coredns","PowerDNS/pdns","dnscontrol/dnscontrol","letsencrypt/boulder"],
 "Payments":["stripe/stripe-node","stripe/stripe-python","razorpay/razorpay-node","woocommerce/woocommerce"],
 "Ecommerce":["medusajs/medusa","saleor/saleor","woocommerce/woocommerce","bagisto/bagisto","vendure-ecommerce/vendure"],
 "Food delivery / ordering":["openfoodfacts/openfoodfacts-server","openstreetmap/openstreetmap-website","valhalla/valhalla","medusajs/medusa","odoo/odoo"],
 "Developer infrastructure":["docker/compose","kubernetes/kubernetes","prometheus/prometheus","grafana/grafana","fastapi/fastapi"],
};

export const discoveryKeywords:Record<string,string>={"Editing":"video editor","Video / film / movie":"video processing","Animation":"animation","SEO":"seo","Ads / Meta Ads":"marketing api","Hosting":"self hosted deployment","Domains / DNS":"dns management","Payments":"payment gateway","Ecommerce":"ecommerce","Food delivery / ordering":"food delivery","Developer infrastructure":"developer tools"};
