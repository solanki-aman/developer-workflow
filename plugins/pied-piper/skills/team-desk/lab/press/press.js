/* Original cut-paper illustrations shared by the landing page and local board. */
function illustration(markup, viewBox = "0 0 180 180") {
  const el = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  el.setAttribute("viewBox", viewBox);
  el.setAttribute("class", "etch");
  el.setAttribute("aria-hidden", "true");
  el.innerHTML = markup;
  return el;
}
function engraving(i) {
  const motifs = [
    /* Route map */
    '<g transform="rotate(-9 90 96)"><path fill="#fffdf0" d="M21 59l47-15 45 21 43-13v86l-43 14-45-19-47 14Z"/><path fill="#9aebcd" d="M68 44v89l45 19V65Z"/><path fill="#a7d9ff" stroke="none" d="M24 107l27-13 6 14-33 16Zm96-20 33-15v12l-33 10Z"/><path d="M41 124q-9-39 41-27t50-17" stroke-dasharray="4 7" fill="none"/><circle cx="41" cy="124" r="7" fill="#ff9777"/><g class="bob"><path fill="#ff685c" d="M104 42a26 26 0 1 1 52 0c0 19-26 44-26 44s-26-25-26-44Z"/><circle cx="130" cy="42" r="10" fill="#fff8bd"/></g></g>',
    /* Telescope */
    '<path d="M88 93l-31 60m31-60 35 60m-35-60v59" fill="none" stroke-width="8"/><path stroke="#ffd186" stroke-width="3" d="M88 93l-31 60m31-60 35 60m-35-60v59"/><g class="swing"><g transform="rotate(-25 90 78)"><path d="M17 68h46v20H17Z" fill="#b7abff"/><path d="M38 62h69v31H38Z" fill="#fff9ee"/><path d="M65 59l78-12v62L65 97Z" fill="#ff965c"/><path d="M69 67l64-10" stroke="#ffebad" stroke-width="5"/><path fill="#fef2dc" d="M128 46h14v64h-14Z"/><ellipse cx="144" cy="78" rx="14" ry="32" fill="#80e6f0"/><path d="M141 61l5-6" stroke="white" stroke-width="4"/></g></g><circle cx="90" cy="96" r="11" fill="#ffdc60"/>',
    /* Branches */
    '<path fill="none" stroke-width="14" d="M48 142V37m0 86c0-42 79-21 79-76"/><path stroke="#fff8cc" stroke-width="6" fill="none" d="M48 142V37m0 86c0-42 79-21 79-76"/><circle cx="48" cy="38" r="19" fill="#ffe375"/><circle cx="48" cy="140" r="19" fill="#9d8bff"/><g class="bob"><circle cx="127" cy="45" r="30" fill="#68dfb2"/><path d="M114 45l10 10 16-21" fill="none"/></g>',
    /* Bug hunt */
    '<g class="swing"><path fill="#9365ea" d="M101 116l17-17 44 43q7 12-11 21Z"/><circle cx="73" cy="74" r="57" fill="#ffdd71"/><circle cx="73" cy="74" r="46" fill="#ebffff"/><path d="M44 60l5-7" stroke="white" stroke-width="8"/><g transform="rotate(-24 73 75)"><path d="M62 57l-8-12m27 11 8-12M47 69l52 12M47 83l52-17M50 98l46-8" fill="none"/><rect x="54" y="54" rx="19" width="38" height="48" fill="#ff6979"/><path d="M55 72h36M73 72v29" fill="none"/><circle cx="73" cy="62" r="3" fill="#164859"/></g></g>',
    /* Megaphone */
    '<g transform="rotate(-19 87 92)"><path d="M49 91l20 61h24L71 86Z" fill="#a694ff"/><rect x="20" y="61" width="65" height="42" rx="14" fill="#ff8667"/><path d="M59 61q42-8 70-32v105q-27-23-70-31Z" fill="#fffbe4"/><path d="M62 90l52 4v22L62 98Z" fill="#ffd866" stroke="none"/><ellipse cx="131" cy="81" rx="18" ry="53" fill="#ff795a"/><ellipse cx="133" cy="81" rx="9" ry="26" fill="#ffde8a"/><path class="bob" d="M156 62l9-7m-8 24h14m-15 16 11 6" fill="none"/></g>',
    '<rect x="17" y="37" width="146" height="106" rx="17" fill="#fafafa"/><path fill="#8fc9ff" d="M17 65V52q0-15 17-15h112q17 0 17 15v13Z"/><path d="M34 51h1m10 0h1m10 0h1M67 86l-17 14 17 15m45-29 17 14-17 15M96 82l-13 38" fill="none" stroke-width="6"/>',
    '<path d="M90 17l61 23v48q0 43-61 76-61-33-61-76V40Z" fill="#49c59c"/><path d="M90 23v134q55-33 55-69V44Z" fill="#9deaa2" stroke="none"/><path d="M56 86l23 23 46-51" stroke-width="13" fill="none"/><path d="M56 86l23 23 46-51" stroke="#fff" stroke-width="6" fill="none"/>',
  ];
  return illustration(
    '<ellipse cx="91" cy="159" rx="60" ry="8" fill="#32499a" opacity=".12"/><g stroke="#203968" stroke-width="4.4" stroke-linejoin="round" stroke-linecap="round">' +
      motifs[i] +
      '</g><path d="M26 13q1 14 13 14-12 1-13 14-2-13-13-14 11 0 13-14M153 107q1 10 10 10-10 1-10 11-1-10-10-11 9 0 10-10" fill="#fff"/>',
  );
}
function landscape() {
  const cloud =
    '<path fill="#fff" d="M0 36q0-18 28-15C38-9 78-6 84 18q25-6 29 12 18-3 25 6Z"/>';
  const pine = (x, y, s) =>
    `<g transform="translate(${x} ${y}) scale(${s})"><path d="M0 0v-41" stroke="#25598c" stroke-width="5"/><path fill="#10836f" d="M0-78l-20 42h8l-16 22h56L12-36h8Z"/><path fill="#51c894" d="M0-78l-20 42h8l-16 22H0Z"/></g>`;
  const town = (x, y, r) =>
    `<g transform="translate(${x} ${y}) scale(${r})"><path d="M-102 0Q0-30 102 0L52 58 21 55 0 83-60 57Z" fill="#7883d6"/><path d="M-102 0l62 15 40 68-60-26Zm123 55L53 5l49-5-50 58Z" fill="#5266ac"/><ellipse rx="103" ry="23" fill="#83d4ae"/><ellipse cy="-6" rx="97" ry="19" fill="#d9ec94"/>${pine(-65, -4, 0.89)}${pine(57, -6, 1.15)}${pine(75, 1, 0.68)}<path fill="#fff9e8" d="M-38-36l25-28 45 23V0l-45 7-25-8Z"/><path d="M-12-51l44 8V0l-44 7Z" fill="#ffd3a9"/><path fill="#d45667" d="M-44-38l30-33 41 4 14 32-49-3-9-20-19 23Z"/><path fill="#475484" d="M-29-26h10v27h-10Zm29 5h9v12H0Zm15 0h9v12h-9Z"/><path stroke="#596bb7" stroke-width="3" d="M15-68v-35"/><path d="M16-103l31 7-31 9Z" fill="#fb6a49"/>${pine(-48, 8, 0.59)}</g>`;
  const sky = illustration(
    `<g class="clouds"><g transform="translate(85 62)">${cloud}</g><g transform="translate(975 53) scale(.78)">${cloud}</g><g transform="translate(431 114) scale(.72)">${cloud}</g><g transform="translate(787 186) scale(.57)">${cloud}</g></g>
 <g stroke="#5685b3" fill="none" stroke-linecap="round" stroke-width="2.5" stroke-dasharray="5 10"><path class="flight" d="M-5 273C156 290 311 78 439 201S575 317 681 249C818 153 939 301 1073 220S1184 121 1290 166"/></g>
 <g class="islands">${town(80, 234, 0.86)}${town(1203, 247, 0.88)}</g>
 <g class="balloon"><path d="M842 99l10 26h14l10-26" stroke="#845373" stroke-width="2" fill="none"/><path fill="#b5554a" d="M849 121h20l-3 10h-14Z"/><path fill="#ff795a" d="M844 106c-53-50 17-85 39-55 15 20 1 39-9 55Z"/><path fill="#fff5d0" d="M850 106q-32-49 9-66-19 31-3 66Zm18 0q32-49-9-66 19 31 3 66Z"/></g>
 <path fill="none" stroke="#4362a2" stroke-width="3" stroke-linecap="round" d="M384 82q11-3 17 7 4-12 16-14M418 54q9 0 13 7 4-10 13-10M920 199q8-2 13 8 4-10 14-11"/>
 <g fill="#ffb647"><path d="M511 182l6 17 16 5-16 5-6 18-6-18-17-5 17-5ZM751 129l4 14 14 4-14 5-4 14-5-14-14-5 14-4Z"/></g>`,
    "0 0 1280 340",
  );
  sky.classList.add("landscape");
  return sky;
}
