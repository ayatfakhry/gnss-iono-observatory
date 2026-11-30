/* Editable text for the site. Numbers in the prose come from docs/report.html and figures/*.csv.
   Numbers shown in charts, tables and the "in plain words" lines are computed live from data/dashboard.json. */
window.SITE = {
  stations: {
    ADIS: ["Addis Ababa", "Ethiopia"], ASGA: ["Asgata", "Cyprus"], BSHM: ["Bet Shemesh", "Israel"], DJIG: ["Djibouti", "Djibouti"],
    HRAO: ["Hartebeesthoek", "South Africa"], ISTA: ["Istanbul", "Türkiye"], MAL2: ["Malindi", "Kenya"], MAS1: ["Maspalomas", "Spain (Canary Is.)"],
    MBAR: ["Mbarara", "Uganda"], NICO: ["Nicosia", "Cyprus"], NKLG: ["Libreville", "Gabon"], RABT: ["Rabat", "Morocco"],
    TUC2: ["Crete (Chania)", "Greece"], VILL: ["Villafranca", "Spain"], WTZR: ["Wettzell", "Germany"], YEBE: ["Yebes", "Spain"]
  },
  order: ["mar2015", "may2024", "aug2024", "oct2024"],
  defaultEvent: "may2024",
  events: {
    mar2015: {
      label: "March 2015 storm", name: "St Patrick's Day storm", short: "17 Mar 2015", featured: "NKLG", verdict: ["down", "Weaker evening peak"],
      lede: "A very strong storm (Kp 7.7). The usual post-sunset burst of irregularities was missing at three low-latitude stations.",
      saw: ["Libreville, Malindi and Maspalomas: evening peak of about 0.07, 0.06 and 0.08, against 1.2, 0.7 and 0.7 on the quiet days.",
        "A weak afternoon bump over Spain and Germany (Villafranca 0.11, Wettzell 0.15, against 0.03 and 0.06)."],
      notsaw: ["No change near Cyprus (0.05 against 0.04).", "No TEC-map or positioning check exists for this event."],
      caution: "GPS only, read with a separate code path for older RINEX 2 files. Quiet baseline is 13 to 15 March (Kp 3.3 or less)."
    },
    may2024: {
      label: "May 2024 storm", name: "May 2024 storm", short: "10 May 2024", featured: "RABT", verdict: ["up", "Spike at mid-latitudes"],
      lede: "The most striking of the four. Over Morocco and Spain the evening signal became far bumpier than on the quiet days before.",
      saw: ["Rabat (Morocco): evening peak 1.82 against 0.04 to 0.15 on quiet days, so 12 times the worst quiet day. GPS, Galileo and BeiDou all show it.",
        "Yebes (Spain): 0.29 against 0.04.",
        "At the five equatorial stations the post-sunset peak was about 40 to 60 percent lower than on quiet days.",
        "Hartebeesthoek (South Africa) rose late in the day (0.15 against 0.03) and was still rising at midnight UTC."],
      notsaw: ["Nothing like Rabat near Egypt: Crete 0.07, Cyprus 0.09 and Nicosia 0.13 stayed low. Bet Shemesh (Israel) rose to 0.20 from 0.05, small next to Rabat. No Egyptian station data is openly available.",
        "No measurable degradation of dual-frequency positioning, even at Rabat."],
      caution: "The storm went on to reach Kp 9.0 on 11 May, which is not in this dataset. Quiet baseline is 7 to 9 May (6 May was rejected as partly disturbed)."
    },
    aug2024: {
      label: "August 2024 storm", name: "August 2024 storm", short: "12 Aug 2024", featured: "MBAR", verdict: ["down", "Weaker evening peak"],
      lede: "A strong storm (Kp 8) that did not repeat the May spike. At the equator the evening peak almost disappeared.",
      saw: ["Mbarara (Uganda): evening peak 0.04 against 1.4 on the quiet days. The receiver tracked normally, so this is not a data gap."],
      notsaw: ["No enhancement at Yebes, Rabat, Crete or Cyprus; all at or below their quiet-day levels.",
        "The CODE map showed higher TEC at Mbarara that evening, yet ROTI was lower. TEC level alone did not predict ROTI."],
      caution: "GPS only, six stations. Quiet baseline is 8 to 10 August (Kp 2.7 or less)."
    },
    oct2024: {
      label: "October 2024 storm", name: "October 2024 storm", short: "10 Oct 2024", featured: "RABT", verdict: ["flat", "May result not reproduced"],
      lede: "A strong storm (Kp up to 8.7) that did not give a clear spike over Morocco or Spain. Only South Africa stood out.",
      saw: ["Hartebeesthoek (South Africa): 0.80 on 10 October against 0.06 on the quiet days."],
      notsaw: ["Rabat and Yebes: the quiet days already had evening peaks as large as the storm day (0.35 to 0.75 at Rabat, against 0.74 on the storm day).",
        "Mbarara: 1.05 against a high quiet level of 1.68. Lower, but not the clear drop seen in August."],
      caution: "Four stations. Quiet baseline is 2, 3 and 5 October (7 and 8 October were rejected as disturbed). This event is the reason the May result should not be generalised."
    }
  }
};
