# Motortest hemma 2026-11-30 (utan propellrar)

Jakobs uttryckliga ja i chatten, propellrar av, nosen framåt, Jakob bakom drönaren. MAV_CMD_DO_MOTOR_TEST, 1 % gas, 5 s, en motor i taget (testordning).

Parametrar lästa live före test: SERVO_BLH_RVMASK 14, SERVO_BLH_AUTO 1, MOT_PWM_TYPE 6, FRAME_CLASS 1, FRAME_TYPE 12, MOT_SPIN_ARM 0,06, MOT_SPIN_MIN 0,15, SERVO1–4_FUNCTION 33–36. Inga parametrar ändrades.

| Motor | Position | Förväntat (ovanifrån) | Observerat (Jakob) |
|---|---|---|---|
| A | fram höger | moturs | moturs ✅ |
| B | bak höger | medurs | medurs ✅ |
| C | bak vänster | moturs | moturs ✅ |
| D | fram vänster | medurs | medurs ✅ |

Slutsats: motorriktningarna är rätt. Felet vid hovringsförsök 1 låg i propellrarna (fel motor och sannolikt upp och ner eller fel typ på C). Nästa: montera rätt propeller per motor (moturs-prop på A och C, medurs-prop på B och D, text uppåt, framkanten lägst i rotationsriktningen), sedan nytt hovringsförsök.
