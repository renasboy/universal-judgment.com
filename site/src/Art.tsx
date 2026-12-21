// The same silhouette forms both halves of the mark.
export function Hand({
  down = false,
  small = false,
}: {
  down?: boolean;
  small?: boolean;
}) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 300 260"
      className={(down ? "down " : "up ") + (small ? "mini" : "heroArt")}
      fill="none"
      stroke="#243153"
      strokeWidth={small ? 10 : 5.5}
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      {!small && (
        <>
          <g strokeWidth="3" stroke="#8076ce" fill="#ffffff">
            <path d="M46 59q-1 16-14 17 13 1 14 17 2-16 14-17-12-1-14-17zM261 155q-1 12-10 13 9 1 10 13 2-12 11-13-9-1-11-13z" />
            <circle cx="39" cy="167" r="4" />
            <circle cx="235" cy="59" r="6" />
          </g>
        </>
      )}
      <g transform={small ? "" : "translate(27 24) scale(.82)"}>
        <g
          transform={
            down
              ? "translate(300 260) rotate(180) rotate(-13 150 130)"
              : "rotate(-13 150 130)"
          }
        >
          <path
            fill="#243153"
            d="M78 127Q123 93 139 49C149 23 173 36 176 59L170 95H216C247 94 251 120 237 134Q253 150 235 167Q244 187 222 196Q222 223 194 223H130L73 197Z"
            transform="translate(2 5)"
          />
          <path
            fill="#fff"
            d="M79 119C103 108 129 82 137 44C141 22 161 25 169 42Q179 60 166 90L215 90C242 90 246 115 232 126Q248 145 229 158Q241 176 219 189Q219 214 195 215H147Q125 215 107 203L80 195Z"
          />
          <path
            fill="#dce2f7"
            stroke="none"
            d="M97 183Q144 211 214 195 209 215 186 212H146Q130 212 99 196Z"
          />
          <path d="M232 126H199Q179 126 186 107M229 158H197Q179 157 186 137M219 189H193Q175 186 181 169M166 90L152 90M132 100q34 4 25 41" />
          <path
            fill={down ? "#ff6558" : "#43cf99"}
            d="M48 109Q48 102 56 102L93 105Q101 105 101 114V203Q101 211 92 211L52 208Q45 208 45 200Z"
          />
          <path d="M52 199l42 3" strokeWidth="7" opacity=".3" />
          <circle cx="74" cy="181" r="7" fill="#fff" strokeWidth="4" />
          {!small && (
            <g strokeWidth="3">
              <path d="M115 183l9 9m2-10 10 10m1-9 7 6M148 48q4-11 10-3" />
            </g>
          )}
        </g>
      </g>
      {!small &&
        (down ? (
          <g transform="rotate(-12 135 67)" fill="#ff798c" strokeWidth="5">
            <path d="M75 90Q48 66 66 25Q71 55 107 62Z M166 56Q194 50 201 22Q215 61 189 80Z" />
          </g>
        ) : (
          <g transform="rotate(-13 134 34)">
            <ellipse cx="134" cy="29" rx="52" ry="13" strokeWidth="15" />
            <ellipse
              cx="134"
              cy="29"
              rx="52"
              ry="13"
              stroke="#ffdd89"
              strokeWidth="7"
            />
          </g>
        ))}
    </svg>
  );
}
