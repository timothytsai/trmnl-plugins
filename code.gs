function doGet() {
  try {
    const calendarId = "XXXXXXXXXXXXXXXX@group.calendar.google.com";
    const cal = CalendarApp.getCalendarById(calendarId);
    
    if (!cal) {
      return ContentService.createTextOutput(JSON.stringify({ error: "Calendar not found" }))
                           .setMimeType(ContentService.MimeType.JSON);
    }
    
    const tz = cal.getTimeZone();
    const now = new Date();
    const threeMonthsFromNow = new Date();
    threeMonthsFromNow.setMonth(now.getMonth() + 3);
    
    const events = cal.getEvents(now, threeMonthsFromNow);
    
    const compactEvents = events.slice(0, 30).map(event => {
      let isAllDay = event.isAllDayEvent();
      const startTime = event.getStartTime();
      let endTime = event.getEndTime();

      if (startTime && endTime) {
        const trueEndTime = new Date(endTime.getTime() - 1000);
        if (startTime.toDateString() !== trueEndTime.toDateString()) {
          isAllDay = true;
        }
        if (isAllDay) {
          endTime = new Date(endTime.getTime() - 60000);
        }
      }

      let dtstartStr, dtendStr;

      if (isAllDay) {
        dtstartStr = Utilities.formatDate(startTime, tz, "yyyy-MM-dd'T'00:00:00");
        dtendStr = Utilities.formatDate(endTime, tz, "yyyy-MM-dd'T'23:59:59");
      } else {
        // FIX: Formats the time into your calendar's true local time string, dropping the "Z" entirely
        dtstartStr = Utilities.formatDate(startTime, tz, "yyyy-MM-dd'T'HH:mm:ss");
        dtendStr = Utilities.formatDate(endTime, tz, "yyyy-MM-dd'T'HH:mm:ss");
      }

      return {
        "DTSTART": dtstartStr,
        "DTEND": dtendStr, 
        "SUMMARY": event.getTitle() || "(No Title)",
        "LOCATION": event.getLocation() || "",
        "all_day": isAllDay 
      };
    });
    
    const output = { "ical": compactEvents };
    
    return ContentService.createTextOutput(JSON.stringify(output))
                           .setMimeType(ContentService.MimeType.JSON);
                         
  } catch (error) {
    return ContentService.createTextOutput(JSON.stringify({ error: error.toString() }))
                           .setMimeType(ContentService.MimeType.JSON);
  }
}