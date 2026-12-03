<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0"
    xmlns="http://www.opengis.net/sld"
    xmlns:ogc="http://www.opengis.net/ogc"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
    xsi:schemaLocation="http://www.opengis.net/sld http://schemas.opengis.net/sld/1.0.0/StyledLayerDescriptor.xsd">
  <NamedLayer>
    <Name>flood_risk</Name>
    <UserStyle>
      <Title>Flood risk (1-5)</Title>
      <FeatureTypeStyle>
        <Rule>
          <Title>1 Low</Title>
          <ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>risk</ogc:PropertyName><ogc:Literal>1</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>
          <PolygonSymbolizer><Fill><CssParameter name="fill">#1a9850</CssParameter><CssParameter name="fill-opacity">0.6</CssParameter></Fill></PolygonSymbolizer>
        </Rule>
        <Rule>
          <Title>2 Moderate</Title>
          <ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>risk</ogc:PropertyName><ogc:Literal>2</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>
          <PolygonSymbolizer><Fill><CssParameter name="fill">#fee08b</CssParameter><CssParameter name="fill-opacity">0.6</CssParameter></Fill></PolygonSymbolizer>
        </Rule>
        <Rule>
          <Title>3 High</Title>
          <ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>risk</ogc:PropertyName><ogc:Literal>3</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>
          <PolygonSymbolizer><Fill><CssParameter name="fill">#fc8d59</CssParameter><CssParameter name="fill-opacity">0.6</CssParameter></Fill></PolygonSymbolizer>
        </Rule>
        <Rule>
          <Title>4 Very High</Title>
          <ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>risk</ogc:PropertyName><ogc:Literal>4</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>
          <PolygonSymbolizer><Fill><CssParameter name="fill">#d73027</CssParameter><CssParameter name="fill-opacity">0.6</CssParameter></Fill></PolygonSymbolizer>
        </Rule>
        <Rule>
          <Title>5 Extreme</Title>
          <ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>risk</ogc:PropertyName><ogc:Literal>5</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>
          <PolygonSymbolizer><Fill><CssParameter name="fill">#7f0000</CssParameter><CssParameter name="fill-opacity">0.7</CssParameter></Fill></PolygonSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
