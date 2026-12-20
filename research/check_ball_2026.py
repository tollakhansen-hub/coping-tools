"""Approximate checks of Ball et al. (2026), doi:10.1111/jcpp.70192."""
# Python 3. Input triples give the estimate and the limits
# of the 95% confidence interval in Ball et al., Figure 3.
from math import log, sqrt, exp, lgamma

anxiety = {
    'Norr 2017': (-0.67, -1.22, -0.11),
    'Osborn 2020': (-0.24, -0.63, 0.15),
    'Papini 2022': (-0.75, -1.15, -0.35),
    'Perkins 2021': (-0.37, -0.81, 0.07),
    'Rheingold 2013': (0.48, -0.63, 1.58),
    'Schleider 2018': (-0.38, -0.81, 0.05),
    'Schleider 2020': (-0.14, -0.41, 0.13),
    'Schleider 2022': (-0.12, -0.22, -0.03),
    'Shapiro 2023': (-0.4, -0.94, 0.14),
    'Shen 2023': (0.13, -0.09, 0.34),
    'Short 2020': (-0.17, -0.69, 0.36),
}
depression = {
    'Cohen 2023': (-0.79, -1.34, -0.23),
    'Dobias 2021': (0.15, -0.02, 0.31),
    'Fitzpatrick 2005': (-0.36, -0.73, 0.02),
    'Fu 2013': (0.39, -0.37, 1.15),
    'Fu 2015': (0.3, -0.17, 0.76),
    'Gerber 2024': (-0.51, -1.14, 0.12),
    'Heaman 2023': (-0.15, -0.38, 0.07),
    'Howard 2018': (0.13, -0.13, 0.38),
    'Osborn 2020': (-0.35, -0.74, 0.04),
    'Perkins 2021': (-0.32, -0.76, 0.12),
    'Ranney 2017': (-0.19, -0.4, 0.02),
    'Riddleston 2023': (-0.37, -0.89, 0.16),
    'Schleider 2018': (-0.02, -0.44, 0.41),
    'Schleider 2020': (-0.12, -0.39, 0.15),
    'Schleider 2022': (-0.2, -0.29, -0.1),
    'Shapiro 2023': (-0.07, -0.61, 0.48),
    'Shen 2023': (0.06, -0.16, 0.28),
}

def fit(rows):
    # Approximate variances from printed intervals
    data = [(y, ((hi-lo)/3.92)**2) for y,lo,hi in rows.values()]
    def model(tau2):
        weights = [1/(v + tau2) for y,v in data]
        total = sum(weights)
        mu = sum(w*y for w,(y,v) in zip(weights,data))/total
        q = sum(w*(y-mu)**2 for w,(y,v) in zip(weights,data))
        loss = sum(log(v+tau2) for y,v in data) + log(total) + q
        return loss, mu, sqrt(1/total)
    # One-dimensional restricted maximum likelihood fit
    left, right = 0.0, 1.0
    for step in range(75):
        a = (2*left + right)/3
        b = (left + 2*right)/3
        if model(a)[0] < model(b)[0]:
            right = b
        else:
            left = a
    _, mean, se = model((left+right)/2)
    return [round(t,4) for t in (mean, mean-1.96*se, mean+1.96*se)]

# Group sizes, post-test means and SDs
def hedges(n1,m1,s1,n0,m0,s0):
    df = n1+n0-2
    sd = sqrt(((n1-1)*s1**2+(n0-1)*s0**2)/df)
    j = exp(lgamma(df/2) - log(df/2)/2 - lgamma((df-1)/2))
    return round(j*(m1-m0)/sd,4)


if __name__ == "__main__":
    sample_sizes = (67, 29, 54, 578, 110, 28, 73, 40, 312, 236, 54, 103, 159,
                    80, 357, 13, 56, 96, 96, 211, 1631, 54, 538, 56, 597)
    print("Table 1 entries", len(sample_sizes), "sum", sum(sample_sizes))
    print("Shared labels", sorted(anxiety.keys() & depression.keys()))
    print("Distinct labels", len(anxiety.keys() | depression.keys()))
    print("Approximate g and 95% limits from rounded inputs")
    print("Anxiety", len(anxiety), fit(anxiety))
    print("Depression grouping", len(depression), fit(depression))
    print("Without Riddleston", fit({k: v for k, v in depression.items() if k != "Riddleston 2023"}))
    print("Riddleston loneliness", hedges(29, 7.10, 1.54, 27, 7.63, 1.30))
    print("Howard stigma", hedges(122, 54.16, 10.21, 114, 54.17, 12.77))
    print("Fu 2013 negative mood", hedges(16, 2.24, .295, 12, 2.05, .641))
