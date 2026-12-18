const RemHelp = (() => {
  const services = [
    ['youtube', 'YouTube', ['youtube.com', 'youtu.be', 'youtube-nocookie.com']],
    ['bilibili', '哔哩哔哩', ['bilibili.com', 'b23.tv', 'bilibili.tv']],
    ['douyin', '抖音', ['douyin.com', 'iesdouyin.com']],
    ['tiktok', 'TikTok', ['tiktok.com']],
    ['x', 'X', ['x.com', 'twitter.com', 't.co']],
    ['instagram', 'Instagram', ['instagram.com']],
    ['vimeo', 'Vimeo', ['vimeo.com']],
    ['facebook', 'Facebook', ['facebook.com', 'fb.watch']],
    ['twitch', 'Twitch', ['twitch.tv']],
    ['niconico', 'Niconico', ['nicovideo.jp']],
    ['reddit', 'Reddit', ['reddit.com', 'redd.it']],
    ['xiaohongshu', '小红书', ['xiaohongshu.com', 'xhslink.com']],
    ['youku', '优酷', ['youku.com']],
    ['ixigua', '西瓜视频', ['ixigua.com']],
    ['weibo', '微博', ['weibo.com', 'weibo.cn']],
    ['soundcloud', 'SoundCloud', ['soundcloud.com']],
    ['dailymotion', 'Dailymotion', ['dailymotion.com', 'dai.ly']]
  ]
  function host(value) {
    try {
      const url = new URL(value)
      return !url.username && !url.password && ['http:', 'https:'].includes(url.protocol) ? url.hostname.toLowerCase() : ''
    } catch { return '' }
  }
  function parseLink(value) {
    const match = String(value).match(/https?:\/\/[^\s<>"'\u3000-\u303f\uff01-\uff65]+/i)
    if (!match) return ''
    const url = match[0].replace(/[).,;!?\]}]+$/, '')
    const h = host(url)
    if (!h || !h.includes('.') || h.includes(':') || /^[\d.]+$/.test(h) || /(?:^|\.)(?:localhost|local|internal|lan)$/.test(h)) return ''
    return url
  }
  function platformFor(value) {
    const h = host(value)
    for (const [id, label, domains] of services) if (domains.some(d => h === d || h.endsWith('.' + d))) return {id, label}
    return {id:'generic', label:h.replace(/^www\./,'') || '视频链接'}
  }
  function timeLabel(value) {
    if (typeof value === 'string' && value.includes(':')) return value
    if (value === null || value === undefined || value === '' || !Number.isFinite(Number(value)) || Number(value) < 0) return '—'
    const seconds = Math.floor(Number(value))
    const pad = n => String(n).padStart(2, '0')
    const hours = Math.floor(seconds / 3600)
    const min = Math.floor(seconds / 60) % 60
    return (hours ? hours + ':' + pad(min) : min) + ':' + pad(seconds % 60)
  }
  function sizeLabel(value, approximate=false) {
    if (!(Number(value) > 0)) return '未知'
    let n = Number(value)
    const units = ['B','KB','MB','GB','TB']
    let i=0
    while (n>=1024 && i<units.length-1) { n/=1024; i++ }
    return (approximate ? '约 ' : '') + (i===0 ? Math.round(n) : n.toFixed(1)) + ' ' + units[i]
  }
  return {parseLink, platformFor, sizeLabel, timeLabel}
})()
if (typeof module !== 'undefined' && module.exports) module.exports = RemHelp